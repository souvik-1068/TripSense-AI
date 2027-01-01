from sqlalchemy.orm import relationship
from sqlalchemy import (
    CheckConstraint,
    Integer,
    String,
    Text,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from backend.database.base import Base


class Destination(Base):

    __tablename__ = "destinations"

    __table_args__ = (
        CheckConstraint(
            "daily_budget > 0",
            name="positive_daily_budget",
        ),
        CheckConstraint(
            "ideal_days > 0",
            name="positive_ideal_days",
        ),
    )

    destination_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=False,
    )

    destination: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        unique=True,
    )

    state: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    category: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    interests: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    daily_budget: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    ideal_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    best_season: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    collection_areas = relationship(
        "CollectionArea",
        back_populates="destination",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    features = relationship(
        "DestinationFeature",
        back_populates="destination",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    place_links = relationship(
        "DestinationPlace",
        back_populates="destination",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self):
        return (
            f"Destination("
            f"id={self.destination_id}, "
            f"name={self.destination!r})"
        )
