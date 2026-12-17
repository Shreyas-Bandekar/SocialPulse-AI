from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, SmallInteger, String, Text, func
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


class CollectedBlueskyPost(Base):
    __tablename__ = "collected_bluesky_posts"
    __table_args__ = (
        CheckConstraint(
            "sentiment_id IN (0, 1, 2)",
            name="ck_collected_bluesky_posts_sentiment_id",
        ),
        CheckConstraint(
            "(sentiment_id = 0 AND sentiment_label = 'negative') OR "
            "(sentiment_id = 1 AND sentiment_label = 'neutral') OR "
            "(sentiment_id = 2 AND sentiment_label = 'positive')",
            name="ck_collected_bluesky_posts_label_matches_id",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    uri: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    cid: Mapped[str | None] = mapped_column(String(200), nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    author_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    post_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    like_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    repost_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    reply_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    language: Mapped[str | None] = mapped_column(String(35), nullable=True)
    source_platform: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="bluesky",
    )
    sentiment_label: Mapped[str] = mapped_column(String(8), nullable=False)
    sentiment_id: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    query: Mapped[str] = mapped_column(String(200), nullable=False)
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )


class BlueskyCollectionRun(Base):
    __tablename__ = "bluesky_collection_runs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    query: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    searched_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    collected_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    duplicate_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    cursor: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
