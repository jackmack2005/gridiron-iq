
from logging.config import fileConfig

from alembic import context

from sqlalchemy import create_engine, pool

from app.core.config import load_database_settings
from app.db.base import Base

# Import models so their tables are registered
# with SQLAlchemy metadata.
import app.db.models


config = context.config


if config.config_file_name is not None:

    fileConfig(config.config_file_name)


target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Generate migration SQL without connecting."""

    settings = load_database_settings()

    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True
    )

    with context.begin_transaction():

        context.run_migrations()


def run_migrations_online() -> None:
    """Execute migrations against PostgreSQL."""

    settings = load_database_settings()

    connectable = create_engine(
        settings.database_url,
        poolclass=pool.NullPool,
        connect_args={
            "connect_timeout": 5
        }
    )

    try:

        with connectable.connect() as connection:

            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True
            )

            with context.begin_transaction():

                context.run_migrations()

    finally:

        connectable.dispose()


if context.is_offline_mode():

    run_migrations_offline()

else:

    run_migrations_online()
