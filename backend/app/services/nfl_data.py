import nflreadpy as nfl
import polars as pl


def load_player_stats(
    season: int,
    regular_season_only: bool = True
) -> pl.DataFrame:
    """
    Retrieve weekly NFL player statistics for a given season.

    Args:
        season: NFL season to retrieve.
        regular_season_only: Exclude postseason statistics.

    Returns:
        A Polars DataFrame containing weekly player statistics.
    """

    stats = nfl.load_player_stats(season)

    if regular_season_only:
        stats = stats.filter(
            pl.col("season_type") == "REG"
        )

    return stats

def get_player_stats(
    stats: pl.DataFrame,
    player_name: str
) -> pl.DataFrame:
    """
    Retrieve weekly statistics for a specific player.

    Args:
        stats: DataFrame containing NFL player statistics.
        player_name: Full name of the requested player.

    Returns:
        A DataFrame containing the player's weekly statistics.
    """

    return (
        stats.filter(
            pl.col("player_display_name")
            .str.to_lowercase() == player_name.lower().strip()
        )
        .sort("week")
    )