
import argparse

from datetime import date

from app.db.session import get_engine

from app.services.ingestion_service import (
    NFLIngestionService
)


def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Import NFL player statistics "
            "into the GridironIQ database."
        )
    )

    parser.add_argument(
        "--season",
        type=int,
        required=True,
        help="NFL season to import"
    )

    args = parser.parse_args()

    if not 1999 <= args.season <= date.today().year:

        parser.error(
            "Season must be between 1999 "
            "and the current calendar year."
        )

    print("GridironIQ NFL Data Import")
    print(f"\nSeason: {args.season}")

    print(
        "\nRetrieving and validating "
        "NFLverse statistics..."
    )

    print(
        "Existing weekly records for this "
        "season will be replaced."
    )

    try:

        service = NFLIngestionService()

        result = service.import_season(
            args.season
        )

        print("\n--- Import Summary ---")

        print(
            f"Source records: "
            f"{result.source_record_count:,}"
        )

        print(
            f"Imported weekly records: "
            f"{result.imported_record_count:,}"
        )

        print(
            f"Unique players: "
            f"{result.player_count:,}"
        )

        print(
            f"Import duration: "
            f"{result.elapsed_seconds:.3f} seconds"
        )

        print(
            "\nNFL data import completed successfully!"
        )

        return 0

    except Exception as exc:

        print("\nNFL data import failed.")

        print(
            f"Error type: {type(exc).__name__}"
        )

        if isinstance(exc, ValueError):
            print(f"Details: {exc}")

        print(
            "No incomplete import transaction "
            "will be committed."
        )

        return 1

    finally:

        if get_engine.cache_info().currsize:

            get_engine().dispose()


if __name__ == "__main__":
    raise SystemExit(main())
