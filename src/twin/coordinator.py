"""Digital-twin coordination and plan verdict logic."""

from uuid import uuid4

from schemas.dispatch import DispatchPlan
from schemas.twin import Verdict
from twin.sandbox import DecisionSandbox


class DTCoordinator:
    """Evaluate plans and emit approved, rejected, or revised verdicts."""

    def __init__(self, sandbox: DecisionSandbox) -> None:
        """Initialize coordinator with a decision sandbox."""

        self.sandbox = sandbox

    def evaluate(self, plan: DispatchPlan) -> Verdict:
        """Run all sandbox scenarios and return a typed verdict."""

        report = self.sandbox.simulate(plan)
        if report.base_passed and not report.violations:
            status = "APPROVED"
            reason = "The plan passed the base case and every stress scenario."
        elif report.violations:
            status = "REJECTED"
            reason = "The plan violated one or more twin safety constraints."
        else:
            status = "REVISE"
            reason = "The base case failed but may be revised into a safe plan."
        return Verdict(
            decision_id=uuid4(),
            plan_id=plan.plan_id,
            status=status,
            violations=report.violations,
            stress_results=report.stress_results,
            reason=reason,
        )
