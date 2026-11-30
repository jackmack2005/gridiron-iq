
import argparse

from time import perf_counter

from polars.testing import assert_frame_equal

from app.analytics.scoring import (
    STANDARD,
    HALF_PPR,
    FULL_PPR,
    calculate_fantasy_points
)

from app.analytics.player_rankings import (
    build_player_analytics
)

from app.db.repositories.nfl_repository import (
    load_stored_player_stats,
    WEEKLY_SCHEMA
)

from app.services.ingestion_service import (
    prepare_season_data
)

from app.services.nfl_data import (
    load_player_stats
)

import polars as pl


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--season",
        type=int,
        default=2025
    )

    args = parser.parse_args()

    season = args.season

    print(
        "GridironIQ Database Import Verification"
    )

    print(f"\nSeason: {season}")

    # Retrieve the original NFLverse data.

    start = perf_counter()

    source_stats = load_player_stats(season)

    source_elapsed = (
        perf_counter() - start
    ) * 1000

    # Apply the same ingestion transformation.

    prepared = prepare_season_data(
        source_stats,
        season
    )

    expected_stats = pl.DataFrame(
        prepared.weekly_records,
        schema=WEEKLY_SCHEMA
    )

    # Retrieve the persisted database data.

    start = perf_counter()

    database_stats = load_stored_player_stats(
        season
    )

    database_elapsed = (
        perf_counter() - start
    ) * 1000

    print("\n--- Record Counts ---")

    print(
        f"NFLverse records: "
        f"{expected_stats.height:,}"
    )

    print(
        f"PostgreSQL records: "
        f"{database_stats.height:,}"
    )

    # Compare every stored identity and scoring field.

    assert_frame_equal(
        expected_stats.sort([
            "player_id", "season", "week"
        ]),

        database_stats.sort([
            "player_id", "season", "week"
        ])
    )

    print(
        "\nRaw data comparison: PASSED"
    )

    scoring_formats = {
        "Standard": STANDARD,
        "Half-PPR": HALF_PPR,
        "Full-PPR": FULL_PPR
    }

    print("\n--- Analytics Comparisons ---")

    for name, settings in scoring_formats.items():

        source_analytics = build_player_analytics(
            calculate_fantasy_points(
                expected_stats,
                settings
            )
        ).sort("player_id")

        database_analytics = build_player_analytics(
            calculate_fantasy_points(
                database_stats,
                settings
            )
        ).sort("player_id")

        assert_frame_equal(
            source_analytics,
            database_analytics
        )

        print(
            f"{name}: PASSED "
            f"({database_analytics.height} players)"
        )

    print("\n--- Data Retrieval Timing ---")

    print(
        f"NFLverse: {source_elapsed:.2f} ms"
    )

    print(
        f"PostgreSQL: {database_elapsed:.2f} ms"
    )

    print(
        "\nDatabase import verification successful!"
    )


if __name__ == "__main__":
    main()
