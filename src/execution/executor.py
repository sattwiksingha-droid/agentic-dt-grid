"""Approval-gated plan execution and digital-twin mirroring."""

from schemas.dispatch import DispatchPlan
from schemas.twin import Verdict
from twin.representation import SystemRepresentation


class Execution:
    """Execute plans only after an approved twin verdict."""

    def apply(
        self, plan: DispatchPlan, verdict: Verdict, representation: SystemRepresentation
    ) -> bool:
        """Mirror and record plan execution only for APPROVED verdicts."""

        if verdict.status != "APPROVED":
            return False
        representation.mirror(plan.schedule)
        return True
