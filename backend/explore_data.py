
import nflreadpy as nfl
import polars as pl

# Configuration
SEASON = 2025
PLAYER_NAME = "Jaxon Smith-Njigba"

# Load weekly NFL player statistics
print(f"Loading NFL player statistics for {SEASON}...")

stats = nfl.load_player_stats(SEASON)

print(f"Successfully loaded {stats.height:,} records.")
print(f"Available columns: {stats.width}")

# Calculate half-PPR fantasy points
stats = stats.with_columns(
    (
        pl.col("fantasy_points")
        + (pl.col("receptions").fill_null(0) * 0.5)
    ).alias("fantasy_points_half_ppr")
)

# Filter for selected player and regular season
player_stats = stats.filter(
    (pl.col("player_display_name") == PLAYER_NAME)
    & (pl.col("season_type") == "REG")
)

# Select relevant fantasy football statistics
player_stats = player_stats.select([
    "player_display_name",
    "week",
    "opponent_team",
    "carries",
    "rushing_yards",
    "rushing_tds",
    "receptions",
    "receiving_yards",
    "receiving_tds",
    "fantasy_points",
    "fantasy_points_half_ppr",
    "fantasy_points_ppr"
])

# Sort by week
player_stats = player_stats.sort("week")

# Display all selected rows and columns
pl.Config.set_tbl_rows(30)
pl.Config.set_tbl_cols(-1)

print(f"\nWeekly statistics for {PLAYER_NAME}:")
print(player_stats)

# Calculate total and average fantasy points
total_points = player_stats["fantasy_points_half_ppr"].sum()
average_points = player_stats["fantasy_points_half_ppr"].mean()

# Display player summary
print("\n--- Player Summary ---")
print(f"Player: {PLAYER_NAME}")
print(f"Season: {SEASON}")
print(f"Weekly records: {player_stats.height}")
print(f"Total Half-PPR Points: {total_points:.2f}")

if average_points is not None:
    print(f"Average Half-PPR Points: {average_points:.2f}")
else:
    print("No player statistics found.")
