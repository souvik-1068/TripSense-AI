from datetime import datetime

from pgvector.sqlalchemy import Vector

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from backend.database.base import Base, DB_SCHEMA


class EmbeddingFields:

    embedding: Mapped[list[float]] = mapped_column(
        Vector(384),
        nullable=False,
    )

    document_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    content_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    model_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    model_revision: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    embedded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class DestinationEmbedding(
    EmbeddingFields,
    Base,
):

    __tablename__ = "destination_embeddings"

    destination_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            f"{DB_SCHEMA}.destinations.destination_id",
            ondelete="CASCADE",
        ),
        primary_key=True,
        autoincrement=False,
    )


class PlaceEmbedding(
    EmbeddingFields,
    Base,
):

    __tablename__ = "place_embeddings"

    place_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(
            f"{DB_SCHEMA}.places.place_id",
            ondelete="CASCADE",
        ),
        primary_key=True,
        autoincrement=False,
    )
    