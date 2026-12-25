
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty")

        return value


class ChatMessageResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    type: Literal["chat"] = "chat"

    id: int
    match_id: str
    user_id: int
    name: str
    text: str
    created_at: datetime


class ChatHistoryResponse(BaseModel):

    messages: list[ChatMessageResponse]
