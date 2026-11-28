from app.services.nfl_data import (
    load_player_stats,
    get_player_stats
)

SEASON = 2025
PLAYER_NAME = "Jahmyr Gibbs"

# Load the dataset
print(f"Loading NFL statistics for {SEASON}...")

stats = load_player_stats(SEASON)

print(f"Loaded {stats.height:,} records.")

# Retrieve individual player statistics
player = get_player_stats(stats, PLAYER_NAME)

if player.is_empty():
    print(f"No statistics found for {PLAYER_NAME}.")
else:
    print(
        player.select([
            "player_display_name",
            "week",
            "opponent_team",
            "rushing_yards",
            "receiving_yards",
            "receptions",
            "fantasy_points_ppr"
        ])
    )

    print(f"\nWeekly records: {player.height}")
