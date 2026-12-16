from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, SmallInteger, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SentimentPrediction(Base):
    __tablename__ = "sentiment_predictions"
    __table_args__ = (
        CheckConstraint(
            "sentiment_id IN (0, 1, 2)",
            name="ck_sentiment_predictions_sentiment_id",
        ),
        CheckConstraint(
            "(sentiment_id = 0 AND sentiment_label = 'negative') OR "
            "(sentiment_id = 1 AND sentiment_label = 'neutral') OR "
            "(sentiment_id = 2 AND sentiment_label = 'positive')",
            name="ck_sentiment_predictions_label_matches_id",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    input_text: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment_label: Mapped[str] = mapped_column(String(8), nullable=False)
    sentiment_id: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )
