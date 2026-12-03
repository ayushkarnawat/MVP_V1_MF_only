"""Keep body reasons compatible while accepting the admin client's reason header."""
from typing import Any

from pydantic import BaseModel, model_validator

from app.services.admin.audit import request_reason


class ReasonBody(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def with_header_reason(cls, value: Any) -> Any:
        reason = request_reason.get()
        if reason is not None and isinstance(value, dict):
            return {**value, "reason":reason}
        return value
