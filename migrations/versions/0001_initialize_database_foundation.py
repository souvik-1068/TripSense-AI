
"""Initialize TripSense AI database foundation."""

from alembic import op


revision = "0001"

down_revision = None

branch_labels = None

depends_on = None


def upgrade():

    op.execute("""
        CREATE SCHEMA IF NOT EXISTS extensions
    """)

    op.execute("""
        CREATE EXTENSION IF NOT EXISTS postgis
        WITH SCHEMA extensions
    """)

    op.execute("""
        CREATE EXTENSION IF NOT EXISTS vector
        WITH SCHEMA extensions
    """)

    op.execute("""
        CREATE SCHEMA IF NOT EXISTS tripsense
    """)

    op.execute("""
        REVOKE ALL ON SCHEMA tripsense FROM PUBLIC
    """)


def downgrade():

    # Do not use CASCADE.
    # The schema must be empty before removal.

    op.execute("""
        DROP SCHEMA IF EXISTS tripsense
    """)

    # Extensions are intentionally preserved because
    # other database components may depend on them.
