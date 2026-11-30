"""P3 closed-loop orchestration for perception through execution."""

from datetime import datetime
from uuid import uuid4

from agents.feedback import FeedbackAgent
from agents.forecast import ForecastAgent
from agents.planner import PlannerAgent
from execution.executor import Execution
from knowledge.database import GridDatabase
from perception.ingest import Perception
from twin.coordinator import DTCoordinator
from twin.representation import SystemRepresentation
from twin.sandbox import DecisionSandbox


class ClosedLoop:
    """Run the specified revision and approval-gated decision cycle."""

    def __init__(
        self,
        grid_config: dict,
        agents_config: dict,
        database: GridDatabase,
    ) -> None:
        """Initialize all P3 closed-loop components."""

        self.grid_config = grid_config
        self.agents_config = agents_config
        self.database = database
        self.perception = Perception(grid_config)
        self.representation = SystemRepresentation(grid_config)
        self.sandbox = DecisionSandbox(self.representation)
        self.coordinator = DTCoordinator(self.sandbox)
        self.forecast_agent = ForecastAgent(grid_config)
        self.planner = PlannerAgent(grid_config)
        self.executor = Execution()
        self.feedback_agent = FeedbackAgent()

    def run_cycle(self) -> dict:
        """Execute one complete perception-to-approval decision cycle."""

        cycle_id = uuid4()
        observations = self.perception.ingest()
        self.representation.sync(observations)
        forecast = self.forecast_agent.forecast(observations[0].timestamp, 24)
        statuses = []

        plan = self.planner.propose(forecast, statuses, memory=[])
        verdict = None
        max_revisions = int(self.agents_config["planner"]["max_revisions"])
        fallback_used = False
        revisions = 0

        for _ in range(max_revisions):
            verdict = self.coordinator.evaluate(plan)
            if verdict.status == "APPROVED":
                break
            revisions += 1
            plan = self.planner.propose(forecast, statuses, memory=[], dt_feedback=verdict)

        if verdict is None or verdict.status != "APPROVED":
            plan = self.planner.fallback(
                forecast,
                actual_demand_mw=self.representation.demand_mw[:24],
                actual_wind_speed_mps=self.representation.wind_speed_mps[:24],
                actual_solar_irradiance_wm2=self.representation.solar_irradiance_wm2[:24],
            )
            plan.risk_notes.append("Safe fallback plan selected after revision exhaustion")
            verdict = self.coordinator.evaluate(plan)
            fallback_used = True

        if verdict.status != "APPROVED":
            raise RuntimeError("The fallback plan was not approved by the digital twin")

        applied = self.executor.apply(plan, verdict, self.representation)
        trace = self._persist(cycle_id, plan, verdict, applied, fallback_used)
        lesson = self.feedback_agent.learn(
            forecast.demand_mw,
            self.representation.demand_mw[:24],
        )
        self.forecast_agent.set_bias_correction(lesson.bias_correction_mw)
        trace["revisions"] = revisions
        trace["lesson"] = lesson
        return trace

    def _persist(
        self,
        cycle_id,
        plan,
        verdict,
        applied: bool,
        fallback_used: bool,
    ) -> dict:
        """Persist P3 cycle plan, verdict, execution, and explanation."""

        now = datetime.now().isoformat()
        with self.database.connection:
            self.database.connection.execute(
                "INSERT OR REPLACE INTO cycles VALUES (?, ?, ?)",
                (str(cycle_id), now, "EXECUTED" if applied else "BLOCKED"),
            )
            self.database.connection.execute(
                "INSERT OR REPLACE INTO plans VALUES (?, ?, ?, ?, ?)",
                (str(plan.plan_id), str(cycle_id), plan.model_dump_json(), int(fallback_used), now),
            )
            self.database.connection.execute(
                "INSERT OR REPLACE INTO verdicts VALUES (?, ?, ?, ?, ?)",
                (
                    str(verdict.decision_id),
                    str(plan.plan_id),
                    verdict.status,
                    verdict.model_dump_json(),
                    now,
                ),
            )
            if applied:
                execution_id = str(uuid4())
                self.database.connection.execute(
                    "INSERT OR REPLACE INTO executions VALUES (?, ?, ?, ?)",
                    (execution_id, str(plan.plan_id), "APPLIED", now),
                )
            explanation = (
                f"Plan {plan.plan_id} was {verdict.status.lower()}. "
                f"{verdict.reason} Expected cost: {plan.expected_cost:.2f}."
            )
            self.database.connection.execute(
                "INSERT OR REPLACE INTO explanations VALUES (?, ?, ?)",
                (str(verdict.decision_id), explanation, now),
            )
        return {
            "cycle_id": str(cycle_id),
            "plan": plan,
            "verdict": verdict,
            "applied": applied,
            "fallback_used": fallback_used,
            "explanation": explanation,
        }
