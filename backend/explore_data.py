
from app.services.nfl_data import (
    load_player_stats,
    get_player_stats
)

from app.analytics.scoring import (
    calculate_fantasy_points,
    STANDARD,
    HALF_PPR,
    FULL_PPR
)

from app.analytics.player_metrics import (
    calculate_player_metrics
)


SEASON = 2025
PLAYER_NAME = "Jahmyr Gibbs"
SCORING_FORMAT = HALF_PPR


def format_metric(
    value: float | None,
    suffix: str = ""
) -> str:
    """Format a metric for terminal display."""

    if value is None:
        return "N/A"

    return f"{value:.2f}{suffix}"


def main():

    # Load NFL player statistics
    print(f"Loading NFL statistics for {SEASON}...")

    stats = load_player_stats(SEASON)

    print(f"Loaded {stats.height:,} records.")

    # Retrieve selected player's statistics
    player = get_player_stats(stats, PLAYER_NAME)

    if player.is_empty():
        print(f"No statistics found for {PLAYER_NAME}.")
        return

    # Calculate fantasy points
    player = calculate_fantasy_points(
        player,
        SCORING_FORMAT
    )

    # Calculate player performance analytics
    metrics = calculate_player_metrics(player)

    # Display weekly statistics
    print("\n--- Weekly Performance ---")

    print(
        player.select([
            "player_display_name",
            "week",
            "opponent_team",
            "calculated_fantasy_points"
        ])
    )

    # Display player overview
    print("\n--- Player Overview ---")
    print(f"Player: {PLAYER_NAME}")
    print(f"Season: {SEASON}")
    print(f"Games Recorded: {metrics.games_recorded}")
    print(f"Total Points: {metrics.total_points:.2f}")
    print(f"Points Per Game: {metrics.points_per_game:.2f}")

    # Display recent performance
    print("\n--- Recent Performance ---")
    print(f"Last 3 Average: {metrics.last_3_average:.2f}")
    print(f"Last 5 Average: {metrics.last_5_average:.2f}")
    print(
        f"Performance Trend: "
        f"{format_metric(metrics.performance_trend, '%')}"
    )

    # Display scoring distribution
    print("\n--- Scoring Distribution ---")
    print(f"Median: {metrics.median_points:.2f}")
    print(f"Highest Score: {metrics.highest_score:.2f}")
    print(f"Lowest Score: {metrics.lowest_score:.2f}")
    print(f"Floor (20th Percentile): {metrics.floor:.2f}")
    print(f"Ceiling (80th Percentile): {metrics.ceiling:.2f}")

    # Display consistency analytics
    print("\n--- Consistency Analytics ---")
    print(f"Standard Deviation: {metrics.standard_deviation:.2f}")

    cv_percent = (
        metrics.coefficient_of_variation * 100
        if metrics.coefficient_of_variation is not None
        else None
    )

    print(
        f"Coefficient of Variation: "
        f"{format_metric(cv_percent, '%')}"
    )

    print(f"Boom Rate: {metrics.boom_rate:.2f}%")
    print(f"Bust Rate: {metrics.bust_rate:.2f}%")

    print(
        f"Consistency Score: "
        f"{format_metric(metrics.consistency_score, ' / 100')}"
    )


if __name__ == "__main__":
    main()