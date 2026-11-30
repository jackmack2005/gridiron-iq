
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


SEASON = 2025
PLAYER_NAME = "Jahmyr Gibbs"
SCORING_FORMAT = HALF_PPR


# Load NFL statistics
print(f"Loading NFL statistics for {SEASON}...")

stats = load_player_stats(SEASON)

print(f"Loaded {stats.height:,} records.")


# Retrieve player statistics
player = get_player_stats(stats, PLAYER_NAME)

if player.is_empty():
    print(f"No statistics found for {PLAYER_NAME}.")

else:

    # Calculate fantasy points
    player = calculate_fantasy_points(
        player,
        SCORING_FORMAT
    )

    # Display weekly performance
    print(
        player.select([
            "player_display_name",
            "week",
            "opponent_team",
            "rushing_yards",
            "receiving_yards",
            "receptions",
            "calculated_fantasy_points"
        ])
    )

    points = player["calculated_fantasy_points"]

    # Display player summary
    print("\n--- Player Summary ---")
    print(f"Player: {PLAYER_NAME}")
    print(f"Season: {SEASON}")
    print(f"Weekly records: {player.height}")
    print(f"Total Points: {points.sum():.2f}")
    print(f"Average Points: {points.mean():.2f}")
    print(f"Highest Score: {points.max():.2f}")
    print(f"Lowest Score: {points.min():.2f}")