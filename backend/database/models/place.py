
from datetime import datetime
from sqlalchemy.orm import relationship
from geoalchemy2 import Geography

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Float,
    String,
    Text,
    UniqueConstraint,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from backend.database.base import Base


class Place(Base):

    __tablename__ = "places"

    __table_args__ = (
        UniqueConstraint(
            "osm_type",
            "osm_id",
            name="uq_places_osm_identity",
        ),
        CheckConstraint(
            "osm_type IN ('node', 'way', 'relation')",
            name="valid_osm_type",
        ),
        CheckConstraint(
            "osm_id > 0",
            name="positive_osm_id",
        ),
        CheckConstraint(
            "latitude BETWEEN -90 AND 90",
            name="valid_latitude",
        ),
        CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name="valid_longitude",
        ),
    )

    place_id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    osm_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    osm_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    name: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    category: Mapped[str] = mapped_column(
        String(100),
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

    location = mapped_column(
        Geography(
            geometry_type="POINT",
            srid=4326,
            spatial_index=True,
        ),
        nullable=False,
    )

    cuisine: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    opening_hours: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    website: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )


    destination_links = relationship(
        "DestinationPlace",
        back_populates="place",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    
    def __repr__(self):
        return (
            f"Place("
            f"id={self.place_id}, "
            f"name={self.name!r}, "
            f"category={self.category!r})"
        )
