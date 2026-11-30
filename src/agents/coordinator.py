"""P3 DT coordinator agent wrapper."""

from schemas.dispatch import DispatchPlan
from schemas.twin import Verdict
from twin.coordinator import DTCoordinator


class DTCoordinatorAgent:
    """Present twin evaluation through the agent contract."""

    def __init__(self, coordinator: DTCoordinator) -> None:
        """Initialize with a digital-twin coordinator."""

        self.coordinator = coordinator

    def evaluate(self, plan: DispatchPlan) -> Verdict:
        """Evaluate one plan and return a typed verdict."""

        return self.coordinator.evaluate(plan)
