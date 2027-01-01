
from logging.config import fileConfig

from alembic import context

from geoalchemy2 import alembic_helpers

from sqlalchemy import text

from backend.database.base import Base, DB_SCHEMA
from backend.database.session import get_engine

# Import all models so that their tables are
# registered in SQLAlchemy metadata.
import backend.database.models


config = context.config


if config.config_file_name is not None:
    fileConfig(config.config_file_name)


target_metadata = Base.metadata


def include_name(name, type_, parent_names):
    """
    Restrict autogeneration to the application schema.
    Protect Supabase-managed schemas and tables.
    """

    if type_ == "schema":
        return name == DB_SCHEMA

    return True


def run_migrations_offline():
    """
    Generate PostgreSQL migration SQL without
    opening a database connection.
    """

    context.configure(
        dialect_name="postgresql",
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        include_name=include_name,
        include_object=alembic_helpers.include_object,
        compare_type=True,
        version_table_schema="public",
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """
    Reuse the application's configured database engine.
    """

    engine = get_engine()

    with engine.connect() as connection:

        connection.execute(text("""
            SET search_path TO public, extensions
        """))

        connection.commit()

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_schemas=True,
            include_name=include_name,
            include_object=alembic_helpers.include_object,
            process_revision_directives=(
                alembic_helpers.writer
            ),
            render_item=alembic_helpers.render_item,
            compare_type=True,
            compare_server_default=False,
            version_table_schema="public",
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
