
import pytest

from geoalchemy2 import Geography

from sqlalchemy import (
    Integer,
    UniqueConstraint,
    inspect,
)

from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateTable, CreateIndex

from backend.database.base import Base

from backend.database.models import (
    Destination,
    Place,
    CollectionArea,
    DestinationPlace,
    DestinationFeature,
)


MODELS = (
    Destination,
    Place,
    CollectionArea,
    DestinationPlace,
    DestinationFeature,
)


def test_registered_tables():

    expected = {
        "tripsense.destinations",
        "tripsense.places",
        "tripsense.collection_areas",
        "tripsense.destination_places",
        "tripsense.destination_features",
        "tripsense.destination_embeddings",
        "tripsense.place_embeddings",
    }

    assert set(Base.metadata.tables) == expected


@pytest.mark.parametrize("model", MODELS)
def test_application_schema(model):
    assert model.__table__.schema == "tripsense"


@pytest.mark.parametrize("model", MODELS)
def test_primary_key_exists(model):
    assert len(model.__table__.primary_key.columns) >= 1


@pytest.mark.parametrize("model", MODELS)
def test_postgresql_ddl_compiles(model):
    statement = str(
        CreateTable(model.__table__).compile(
            dialect=postgresql.dialect()
        )
    )

    assert "CREATE TABLE" in statement


def test_destination_column_count():
    assert len(Destination.__table__.columns) == 8


def test_destination_feature_column_count():
    assert len(DestinationFeature.__table__.columns) == 37


def test_destination_id_is_not_generated():
    column = Destination.__table__.c.destination_id

    assert column.autoincrement is False


def test_place_osm_identity_unique():
    constraints = [
        constraint
        for constraint in Place.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    ]

    assert any(
        set(constraint.columns.keys())
        == {"osm_type", "osm_id"}
        for constraint in constraints
    )


def test_place_geography_type():
    column = Place.__table__.c.location

    assert isinstance(column.type, Geography)
    assert column.type.geometry_type == "POINT"
    assert column.type.srid == 4326
    assert column.nullable is False


def test_place_spatial_index():
    indexes = [
        str(
            CreateIndex(index).compile(
                dialect=postgresql.dialect()
            )
        ).lower()
        for index in Place.__table__.indexes
    ]

    assert any(
        "using gist" in statement
        and "location" in statement
        for statement in indexes
    )


@pytest.mark.parametrize(
    "column",
    ["name", "cuisine", "opening_hours", "website"],
)
def test_optional_place_metadata(column):
    assert Place.__table__.c[column].nullable


def test_destination_place_composite_primary_key():
    columns = set(
        DestinationPlace.__table__.primary_key.columns.keys()
    )

    assert columns == {
        "destination_id",
        "place_id",
    }


def test_destination_feature_primary_key():
    columns = set(
        DestinationFeature.__table__.primary_key.columns.keys()
    )

    assert columns == {"destination_id"}


@pytest.mark.parametrize(
    "column",
    [
        "food_count",
        "nightlife_count",
        "accommodation_count",
        "attraction_count",
        "rental_count",
        "transport_count",
        "total_places",
        "named_places",
    ],
)
def test_nullable_integer_counts(column):
    field = DestinationFeature.__table__.c[column]

    assert isinstance(field.type, Integer)
    assert field.nullable


@pytest.mark.parametrize(
    "column",
    [
        "center_latitude",
        "center_longitude",
        "radius_m",
        "place_density",
        "category_diversity",
    ],
)
def test_unknown_geographic_features_allowed(column):
    assert DestinationFeature.__table__.c[column].nullable


@pytest.mark.parametrize(
    "column",
    [
        "has_osm_data",
        "has_collection_area",
        "destination_text",
    ],
)
def test_required_features(column):
    assert not DestinationFeature.__table__.c[column].nullable


@pytest.mark.parametrize(
    "model",
    [
        CollectionArea,
        DestinationPlace,
        DestinationFeature,
    ],
)
def test_foreign_keys_use_cascade(model):
    assert model.__table__.foreign_keys

    for foreign_key in model.__table__.foreign_keys:
        assert foreign_key.ondelete == "CASCADE"


def test_orm_relationship_configuration():
    configure_mappers()

    relationships = inspect(Destination).relationships

    assert "collection_areas" in relationships
    assert "features" in relationships
    assert "place_links" in relationships


def test_destination_feature_scalar_relationship():
    relationship = inspect(
        Destination
    ).relationships["features"]

    assert relationship.uselist is False


def test_destination_place_relationships():
    relationships = inspect(
        DestinationPlace
    ).relationships

    assert "destination" in relationships
    assert "place" in relationships


def test_unmapped_destination_feature():
    feature = DestinationFeature(
        destination_id=1,
        has_osm_data=False,
        has_collection_area=False,
        destination_text="Sample destination",
    )

    assert feature.food_count is None
    assert feature.total_places is None
    assert feature.place_density is None
    assert feature.has_osm_data is False
