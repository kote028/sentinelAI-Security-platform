from alembic import context
from backend.app.core.database import Base, engine
from backend.app.models import entities  # noqa: F401

with engine.begin() as connection:
    context.configure(
        connection=connection, target_metadata=Base.metadata, compare_type=True
    )
    with context.begin_transaction():
        context.run_migrations()
