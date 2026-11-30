
from time import perf_counter

import polars as pl

from app.services.nfl_data import load_player_stats

from app.analytics.scoring import (
    calculate_fantasy_points,
    STANDARD,
    HALF_PPR,
    FULL_PPR
)

from app.analytics.player_rankings import (
    build_player_analytics,
    rank_players,
    compare_players
)


# Configuration
SEASON = 2025
SCORING_FORMAT = HALF_PPR

MIN_GAMES = 10
POSITION = "WR"
RANKING_METRIC = "consistency_score"
LEADERBOARD_SIZE = 15

COMPARISON_PLAYERS = [
    "Jaxon Smith-Njigba",
    "Nico Collins",
    "Amon-Ra St. Brown"
]


def main():

    pl.Config.set_tbl_rows(20)
    pl.Config.set_tbl_cols(-1)
    pl.Config.set_tbl_width_chars(180)
    pl.Config.set_fmt_float("full")
    pl.Config.set_float_precision(2)

    # Load NFL statistics
    print(f"Loading NFL statistics for {SEASON}...")

    stats = load_player_stats(SEASON)

    print(f"Loaded {stats.height:,} weekly records.")

    # Calculate fantasy points for the entire dataset
    stats = calculate_fantasy_points(
        stats,
        SCORING_FORMAT
    )

    # Measure analytics processing time
    start_time = perf_counter()

    analytics = build_player_analytics(stats)

    elapsed = perf_counter() - start_time

    print(
        f"\nGenerated analytics for "
        f"{analytics.height:,} players."
    )

    print(
        f"Analytics processing time: "
        f"{elapsed:.4f} seconds."
    )

    # Generate positional rankings
    rankings = rank_players(
        analytics,
        position=POSITION,
        sort_by=RANKING_METRIC,
        min_games=MIN_GAMES,
        limit=LEADERBOARD_SIZE
    )

    print(
        f"\n--- Top {LEADERBOARD_SIZE} "
        f"{POSITION} Rankings ---"
    )

    print(f"Ranked by: {RANKING_METRIC}")
    print(f"Minimum games: {MIN_GAMES}")

    ranking_columns = list(dict.fromkeys([
        "rank",
        "player_name",
        "position",
        "games_recorded",
        "total_points",
        "points_per_game",
        "floor",
        "ceiling",
        "consistency_score",
        RANKING_METRIC
    ]))

    print(rankings.select(ranking_columns))

    # Resolve player names to unique player IDs
    comparison_ids = []

    for name in COMPARISON_PLAYERS:

        matches = analytics.filter(
            pl.col("player_name").str.to_lowercase()
            == name.strip().lower()
        )

        if matches.height != 1:
            print(
                f"\nUnable to uniquely identify: {name}"
            )
            return

        comparison_ids.append(
            matches["player_id"][0]
        )

    # Compare selected players
    comparison = compare_players(
        analytics,
        comparison_ids
    )

    print("\n--- Player Comparison ---")

    print(
        comparison.select([
            "player_name",
            "position",
            "games_recorded",
            "total_points",
            "points_per_game",
            "last_3_average",
            "floor",
            "ceiling",
            "boom_rate",
            "bust_rate",
            "consistency_score"
        ])
    )


if __name__ == "__main__":
    main()