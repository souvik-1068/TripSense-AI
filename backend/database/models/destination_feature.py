from sqlalchemy.orm import relationship
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    Text,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from backend.database.base import Base


COUNT_COLUMNS = (
    "food_count",
    "nightlife_count",
    "accommodation_count",
    "attraction_count",
    "rental_count",
    "transport_count",
    "total_places",
    "named_places",
)


PROPORTION_COLUMNS = (
    "food_proportion",
    "nightlife_proportion",
    "accommodation_proportion",
    "attraction_proportion",
    "rental_proportion",
    "transport_proportion",
)


DENSITY_COLUMNS = (
    "place_density",
    "named_place_density",
    "log_place_density",
    "food_density",
    "nightlife_density",
    "accommodation_density",
    "attraction_density",
    "rental_density",
    "transport_density",
)


class DestinationFeature(Base):

    __tablename__ = "destination_features"

    __table_args__ = (
        CheckConstraint(
            "center_latitude BETWEEN -90 AND 90",
            name="valid_center_latitude",
        ),
        CheckConstraint(
            "center_longitude BETWEEN -180 AND 180",
            name="valid_center_longitude",
        ),
        CheckConstraint(
            "radius_m > 0",
            name="positive_radius",
        ),
        CheckConstraint(
            "radius_km > 0",
            name="positive_radius_km",
        ),
        CheckConstraint(
            "collection_area_km2 > 0",
            name="positive_collection_area",
        ),
        CheckConstraint(
            "named_places <= total_places",
            name="valid_named_place_count",
        ),
        *(
            CheckConstraint(
                f"{column} >= 0",
                name=f"nonnegative_{column}",
            )
            for column in COUNT_COLUMNS + DENSITY_COLUMNS
        ),
        *(
            CheckConstraint(
                f"{column} BETWEEN 0 AND 1",
                name=f"valid_{column}",
            )
            for column in PROPORTION_COLUMNS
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

    # Geographic collection information

    center_latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    center_longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    radius_m: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    # Category counts

    food_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    nightlife_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    accommodation_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    attraction_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    rental_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    transport_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    total_places: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    named_places: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    # Metadata coverage

    name_coverage: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    cuisine_coverage: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    opening_hours_coverage: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    website_coverage: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    # Geographic availability flags

    has_osm_data: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    has_collection_area: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    # Geographic density features

    radius_km: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    collection_area_km2: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    place_density: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    named_place_density: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    log_place_density: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    # Category density and proportion features

    food_density: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    food_proportion: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    nightlife_density: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    nightlife_proportion: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    accommodation_density: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    accommodation_proportion: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    attraction_density: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    attraction_proportion: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    rental_density: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    rental_proportion: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    transport_density: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    transport_proportion: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    # Machine learning features

    category_diversity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    destination_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )


    destination = relationship(
        "Destination",
        back_populates="features",
    )

    def __repr__(self):
        return (
            f"DestinationFeature("
            f"destination_id={self.destination_id}, "
            f"has_osm_data={self.has_osm_data})"
        )
