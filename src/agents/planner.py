"""LLM planner with deterministic optimizer fallback."""

import hashlib
import json
from collections.abc import Iterable
from uuid import uuid4

from llm.gemini_client import GeminiClient
from llm.response_parser import parse_model_payload
from schemas.dispatch import DispatchPlan
from schemas.forecast import Forecast
from schemas.grid import ConsumerStatus, GeneratorStatus
from schemas.twin import Verdict


class PlannerAgent:
    """Form proposals with Gemini or a deterministic economic-dispatch fallback."""

    def __init__(self, config: dict, client: GeminiClient | None = None) -> None:
        """Initialize planner and response-cache settings."""

        self.config = config
        self.client = client or GeminiClient()
        self.cache: dict[str, str] = {}

    def propose(
        self,
        forecast: Forecast,
        statuses: Iterable[ConsumerStatus | GeneratorStatus],
        memory: list[str],
        dt_feedback: Verdict | None = None,
    ) -> DispatchPlan:
        """Attempt a validated Gemini proposal, then use deterministic fallback."""

        prompt = self._prompt(forecast, statuses, memory, dt_feedback)
        digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        if digest in self.cache:
            payload = self.cache[digest]
        elif self.client.is_available():
            try:
                payload = self._generate_with_retries(prompt)
                self.cache[digest] = payload
            except (RuntimeError, ValueError):
                payload = ""
        else:
            payload = ""
        if payload:
            try:
                parsed = parse_model_payload(payload, DispatchPlan)
                if isinstance(parsed, DispatchPlan):
                    return parsed
            except ValueError:
                pass
        return self.fallback(forecast)

    def fallback(
        self,
        forecast: Forecast,
        actual_demand_mw: list[float] | None = None,
        actual_wind_speed_mps: list[float] | None = None,
        actual_solar_irradiance_wm2: list[float] | None = None,
    ) -> DispatchPlan:
        """Create an economic-dispatch fallback plan without an API key."""

        demand = [value * 1.20 for value in (actual_demand_mw or forecast.demand_mw)]
        schedule: list[dict[str, float]] = []
        prior_hydro = 0.0
        hydro_budget = float(
            self.config["generators"]["hydro"].get("daily_energy_budget_mwh", 10000.0)
        )
        hydro_remaining = hydro_budget * max(1, len(demand) // 24)
        hydro_capacity = float(self.config["generators"]["hydro"]["capacity_mw"])
        hydro_ramp = float(self.config["generators"]["hydro"]["ramp_mw_per_hour"])
        geothermal = float(self.config["generators"]["geothermal"]["capacity_mw"])
        for load in demand:
            desired_hydro = max(0.0, load - geothermal)
            desired_hydro = min(desired_hydro, hydro_capacity, hydro_remaining)
            hydro = max(
                0.0,
                min(desired_hydro, prior_hydro + hydro_ramp),
            )
            if prior_hydro - hydro > hydro_ramp:
                hydro = prior_hydro - hydro_ramp
            hydro_remaining -= hydro
            prior_hydro = hydro
            schedule.append(
                {
                    "wind": 0.0,
                    "solar": 0.0,
                    "hydro": hydro,
                    "geothermal": min(geothermal, load),
                }
            )
        return DispatchPlan(
            plan_id=uuid4(),
            horizon_start=forecast.horizon_start,
            schedule=schedule,
            rationale="Deterministic stress-safe fallback dispatch used without an LLM.",
            expected_cost=sum(
                hourly["hydro"] * self.config["generators"]["hydro"]["marginal_cost_per_mwh"]
                + hourly["geothermal"]
                * self.config["generators"]["geothermal"]["marginal_cost_per_mwh"]
                for hourly in schedule
            ),
            risk_notes=["LLM unavailable or invalid", "Stress-safe fallback"],
        )

    def _generate_with_retries(self, prompt: str) -> str:
        """Call Gemini up to two retries for malformed or invalid JSON."""

        last_error: Exception | None = None
        for _ in range(2):
            try:
                payload = self.client.generate_json(prompt)
                parsed = parse_model_payload(payload, DispatchPlan)
                if isinstance(parsed, DispatchPlan):
                    return payload
            except (RuntimeError, ValueError) as exc:
                last_error = exc
        if last_error:
            raise last_error
        raise RuntimeError("Gemini planner returned no valid payload")

    def _prompt(
        self,
        forecast: Forecast,
        statuses: Iterable[ConsumerStatus | GeneratorStatus],
        memory: list[str],
        dt_feedback: Verdict | None,
    ) -> str:
        """Build a canonical prompt for the JSON-only planner contract."""

        status_data = [item.model_dump() for item in statuses]
        feedback = dt_feedback.model_dump(mode="json") if dt_feedback else None
        data = {
            "forecast": forecast.model_dump(mode="json"),
            "statuses": status_data,
            "memory": memory,
            "dt_feedback": feedback,
        }
        return "Return one valid DispatchPlan JSON object.\n" + json.dumps(data, sort_keys=True)
