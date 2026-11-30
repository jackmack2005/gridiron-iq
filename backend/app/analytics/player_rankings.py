
from dataclasses import asdict, fields

import polars as pl

from app.analytics.player_metrics import (
    PlayerMetrics,
    calculate_player_metrics
)


# Supported offensive fantasy football positions
SUPPORTED_POSITIONS = ("QB", "RB", "WR", "TE")

# Define the structure of our aggregated dataset
PLAYER_SCHEMA = {
    "player_id": pl.String,
    "player_name": pl.String,
    "position": pl.String,
    "season": pl.Int32
}

for field in fields(PlayerMetrics):
    PLAYER_SCHEMA[field.name] = (
        pl.Int64
        if field.name == "games_recorded"
        else pl.Float64
    )


def build_player_analytics(
    stats: pl.DataFrame,
    points_column: str = "calculated_fantasy_points",
    boom_threshold: float = 20.0,
    bust_threshold: float = 8.0
) -> pl.DataFrame:
    """
    Build an aggregated analytics dataset for all
    supported offensive fantasy football players.

    Expects statistics from a single NFL season.

    Returns one row per player.
    """

    required_columns = [
        "player_id",
        "player_display_name",
        "position",
        "season",
        "week",
        points_column
    ]

    missing_columns = [
        column for column in required_columns
        if column not in stats.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if bust_threshold >= boom_threshold:
        raise ValueError(
            "Bust threshold must be lower than boom threshold."
        )

    if stats["season"].null_count() > 0:
        raise ValueError("Season values cannot be null.")

    if stats["season"].n_unique() > 1:
        raise ValueError(
            "Player analytics requires a single NFL season."
        )

    # Keep relevant fantasy football players
    stats = stats.filter(
        pl.col("position").is_in(SUPPORTED_POSITIONS)
        & pl.col("player_id").is_not_null()
        & pl.col(points_column).is_not_null()
    )

    # Group weekly performances by unique player ID
    player_groups = stats.partition_by("player_id")

    records = []

    for player in player_groups:

        # Ensure chronological ordering
        player = player.sort("week")

        # Reuse our existing analytics engine
        metrics = calculate_player_metrics(
            player,
            points_column=points_column,
            boom_threshold=boom_threshold,
            bust_threshold=bust_threshold
        )

        # Store player information and calculated metrics
        record = {
            "player_id": player["player_id"][-1],
            "player_name": player["player_display_name"][-1],
            "position": player["position"][-1],
            "season": player["season"][-1],
            **asdict(metrics)
        }

        records.append(record)

    # Return one row per player
    return pl.DataFrame(
        records,
        schema=PLAYER_SCHEMA
    )
    
    
RANKABLE_METRICS = {
    "total_points",
    "points_per_game",
    "last_3_average",
    "last_5_average",
    "median_points",
    "highest_score",
    "lowest_score",
    "standard_deviation",
    "coefficient_of_variation",
    "floor",
    "ceiling",
    "boom_rate",
    "bust_rate",
    "consistency_score",
    "performance_trend"
}

# These metrics are normally better when lower
LOWER_IS_BETTER = {
    "standard_deviation",
    "coefficient_of_variation",
    "bust_rate"
}


def rank_players(
    analytics: pl.DataFrame,
    position: str | None = None,
    sort_by: str = "points_per_game",
    min_games: int = 5,
    limit: int = 10,
    descending: bool | None = None
) -> pl.DataFrame:
    """
    Rank players using a selected performance metric.

    Args:
        analytics: Aggregated player analytics dataset.
        position: Optional QB, RB, WR or TE filter.
        sort_by: Metric used for ranking.
        min_games: Minimum recorded games required.
        limit: Maximum number of results.
        descending: Override default sorting direction.

    Returns:
        Ranked player analytics DataFrame.
    """

    if sort_by not in RANKABLE_METRICS:
        raise ValueError(
            f"Invalid ranking metric: {sort_by}"
        )

    if min_games < 1:
        raise ValueError(
            "Minimum games must be at least 1."
        )

    if limit < 1:
        raise ValueError(
            "Limit must be at least 1."
        )

    # Exclude players with insufficient recorded games
    rankings = analytics.filter(
        pl.col("games_recorded") >= min_games
    )

    # Apply optional position filter
    if position is not None:

        position = position.strip().upper()

        if position not in SUPPORTED_POSITIONS:
            raise ValueError(
                f"Unsupported position: {position}"
            )

        rankings = rankings.filter(
            pl.col("position") == position
        )

    # Exclude undefined ranking metrics
    rankings = rankings.filter(
        pl.col(sort_by).is_not_null()
    )

    # Determine the default sorting direction
    if descending is None:
        descending = sort_by not in LOWER_IS_BETTER

    # Rank players and resolve ties deterministically
    rankings = rankings.sort(
        [sort_by, "player_id"],
        descending=[descending, False]
    )

    # Limit results and assign leaderboard positions
    return (
        rankings.head(limit)
        .with_row_index("rank", offset=1)
    )
    
    
def compare_players(
    analytics: pl.DataFrame,
    player_ids: list[str]
) -> pl.DataFrame:
    """
    Retrieve analytics for multiple players using
    their unique player IDs.

    Results preserve the requested player order.
    """

    # Remove duplicate IDs while preserving order
    player_ids = list(dict.fromkeys(player_ids))

    if len(player_ids) < 2:
        raise ValueError(
            "At least two unique players are required."
        )

    # Verify that every requested player exists
    available_ids = set(
        analytics["player_id"].to_list()
    )

    missing_ids = [
        player_id for player_id in player_ids
        if player_id not in available_ids
    ]

    if missing_ids:
        raise ValueError(
            f"Players not found: {missing_ids}"
        )

    # Create a DataFrame containing the requested IDs
    requested_players = pl.DataFrame({
        "player_id": player_ids,
        "_comparison_order": range(len(player_ids))
    })

    # Join requested players with their analytics
    comparison = requested_players.join(
        analytics,
        on="player_id",
        how="inner"
    )

    return (
        comparison.sort("_comparison_order")
        .drop("_comparison_order")
    )