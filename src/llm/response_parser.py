"""Strict JSON parsing and Pydantic validation for LLM responses."""

import json

from pydantic import BaseModel, ValidationError


def parse_model_payload(payload: str, model: type[BaseModel]) -> BaseModel:
    """Parse one LLM JSON response and validate it against a Pydantic model."""

    try:
        data = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("LLM returned invalid JSON") from exc
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise ValueError("LLM JSON failed schema validation") from exc
