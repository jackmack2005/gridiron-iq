from dataclasses import dataclass
import polars as pl


@dataclass(frozen=True)
class ScoringSettings:
    passing_yard: float = 0.04
    passing_td: float = 4.0
    interception: float = -2.0

    rushing_yard: float = 0.1
    rushing_td: float = 6.0

    receiving_yard: float = 0.1
    receiving_td: float = 6.0
    reception: float = 0.0

    fumble_lost: float = -2.0
    two_point_conversion: float = 2.0
    special_teams_td: float = 6.0


STANDARD = ScoringSettings(reception=0.0)
HALF_PPR = ScoringSettings(reception=0.5)
FULL_PPR = ScoringSettings(reception=1.0)

def calculate_fantasy_points(
    stats: pl.DataFrame,
    settings: ScoringSettings = HALF_PPR
) -> pl.DataFrame:
    """
    Calculate fantasy points using configurable league
    scoring settings.

    Args:
        stats: Weekly NFL player statistics.
        settings: Fantasy league scoring configuration.

    Returns:
        DataFrame with a calculated_fantasy_points column.
    """

    scoring_rules = {
        "passing_yards": settings.passing_yard,
        "passing_tds": settings.passing_td,
        "passing_interceptions": settings.interception,

        "rushing_yards": settings.rushing_yard,
        "rushing_tds": settings.rushing_td,

        "receiving_yards": settings.receiving_yard,
        "receiving_tds": settings.receiving_td,
        "receptions": settings.reception,

        "rushing_fumbles_lost": settings.fumble_lost,
        "receiving_fumbles_lost": settings.fumble_lost,
        "sack_fumbles_lost": settings.fumble_lost,

        "passing_2pt_conversions": settings.two_point_conversion,
        "rushing_2pt_conversions": settings.two_point_conversion,
        "receiving_2pt_conversions": settings.two_point_conversion,

        "special_teams_tds": settings.special_teams_td
    }

    # Verify that all required statistics are available
    missing_columns = [
        column for column in scoring_rules
        if column not in stats.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required statistics: {missing_columns}"
        )

    # Generate scoring expressions
    expressions = [
        pl.col(column).fill_null(0) * multiplier
        for column, multiplier in scoring_rules.items()
    ]

    # Calculate the total fantasy points for each row
    return stats.with_columns(
        pl.sum_horizontal(*expressions)
        .round(2)
        .alias("calculated_fantasy_points")
    )