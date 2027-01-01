from sqlalchemy.orm import relationship
from sqlalchemy import (
    BigInteger,
    ForeignKey,
    Integer,
    Index,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from backend.database.base import Base


class DestinationPlace(Base):

    __tablename__ = "destination_places"

    __table_args__ = (
        Index(
            "ix_destination_places_place_id",
            "place_id",
        ),
    )

    destination_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "tripsense.destinations.destination_id",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )

    place_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(
            "tripsense.places.place_id",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )


    destination = relationship(
        "Destination",
        back_populates="place_links",
    )

    place = relationship(
        "Place",
        back_populates="destination_links",
    )

    def __repr__(self):
        return (
            f"DestinationPlace("
            f"destination_id={self.destination_id}, "
            f"place_id={self.place_id})"
        )
