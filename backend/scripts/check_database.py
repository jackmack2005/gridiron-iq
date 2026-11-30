
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import (
    get_engine,
    get_session_factory
)


def main() -> int:

    print("GridironIQ Database Connection Check")

    engine = None

    try:

        engine = get_engine()

        print(
            f"\nDatabase URL: "
            f"{engine.url.render_as_string(hide_password=True)}"
        )

        session_factory = get_session_factory()

        with session_factory() as session:

            result = session.execute(
                text("""
                    SELECT
                        current_database() AS database,
                        current_user AS username,
                        version() AS server_version
                """)
            ).mappings().one()

            print("\n--- Connection Details ---")

            print(f"Database: {result['database']}")
            print(f"Username: {result['username']}")

            print(
                f"Server version: "
                f"{result['server_version']}"
            )

            health = session.execute(
                text("SELECT 1")
            ).scalar_one()

            if health != 1:

                raise RuntimeError(
                    "Unexpected database health response."
                )

            print(
                "\nDatabase connection successful!"
            )

        return 0

    except ValueError as exc:

        print(
            f"\nConfiguration error: {exc}"
        )

        return 1

    except (SQLAlchemyError, RuntimeError) as exc:

        print("\nDatabase connection failed.")

        print(
            f"Error: {type(exc).__name__}"
        )

        print(
            "Verify PostgreSQL is running and "
            "check your database configuration."
        )

        return 1

    finally:

        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
