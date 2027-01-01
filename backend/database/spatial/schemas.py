
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class SpatialPlace:

    place_id: int

    osm_type: str

    osm_id: int

    name: str | None

    category: str

    latitude: float

    longitude: float

    cuisine: str | None

    opening_hours: str | None

    website: str | None

    source: str

    retrieved_at: datetime

    distance_m: float

    @property
    def distance_km(self) -> float:

        return self.distance_m / 1000.0


@dataclass(frozen=True, slots=True)
class CategoryCount:

    category: str

    place_count: int


@dataclass(frozen=True, slots=True)
class SpatialSummary:

    total_places: int

    named_places: int

    minimum_distance_m: float | None

    maximum_distance_m: float | None

    average_distance_m: float | None

    categories: tuple[CategoryCount, ...]

    @property
    def name_coverage(self) -> float:

        if self.total_places == 0:

            return 0.0

        return self.named_places / self.total_places
