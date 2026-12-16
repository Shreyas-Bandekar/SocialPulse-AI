from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


SentimentLabel = Literal["negative", "neutral", "positive"]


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
    sentiment: SentimentLabel
    sentiment_id: int
    prediction_id: int


class SentimentHistoryItem(BaseModel):
    prediction_id: int
    text: str
    sentiment: SentimentLabel
    sentiment_id: int
    created_at: datetime


class SentimentStatsResponse(BaseModel):
    total_predictions: int
    negative: int
    neutral: int
    positive: int
