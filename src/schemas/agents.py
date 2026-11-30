"""Typed blackboard and lesson contracts."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel


class BlackboardMessage(BaseModel):
    """One typed message exchanged through the coordination blackboard."""

    message_id: UUID
    cycle_id: UUID
    sender: str
    recipient: str | None = None
    kind: Literal[
        "PERCEPTION",
        "FORECAST",
        "GENERATOR_STATUS",
        "CONSUMER_STATUS",
        "PROPOSAL",
        "VERDICT",
        "EXECUTION",
        "ACTUAL",
        "LESSON",
    ]
    payload: dict[str, Any]
    timestamp: datetime


class Lesson(BaseModel):
    """Feedback metrics and bias correction derived from actuals."""

    mae: float
    mape: float
    rmse: float
    bias_correction_mw: float
    note: str
