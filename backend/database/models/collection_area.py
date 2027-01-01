from sqlalchemy.orm import relationship
from sqlalchemy import (
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from backend.database.base import Base


class CollectionArea(Base):

    __tablename__ = "collection_areas"

    __table_args__ = (
        CheckConstraint(
            "latitude BETWEEN -90 AND 90",
            name="valid_latitude",
        ),
        CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name="valid_longitude",
        ),
        CheckConstraint(
            "radius_m > 0",
            name="positive_radius",
        ),
    )

    area_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    destination_id: Mapped[int] = mapped_column(
        ForeignKey(
            "tripsense.destinations.destination_id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    latitude: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    longitude: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    radius_m: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    destination = relationship(
        "Destination",
        back_populates="collection_areas",
    )

    def __repr__(self):
        return (
            f"CollectionArea("
            f"id={self.area_id}, "
            f"destination_id={self.destination_id}, "
            f"radius_m={self.radius_m})"
        )
