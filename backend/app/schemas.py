from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


class SentimentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must not be empty or whitespace-only.")
        return value


class SentimentResponse(BaseModel):
    text: str
    sentiment: Literal["negative", "neutral", "positive"]
    sentiment_id: int
