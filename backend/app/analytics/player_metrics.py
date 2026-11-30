from dataclasses import dataclass
import polars as pl


@dataclass(frozen=True)
class PlayerMetrics:
    games_recorded: int
    total_points: float
    points_per_game: float

    last_3_average: float
    last_5_average: float
    median_points: float

    highest_score: float
    lowest_score: float

    standard_deviation: float
    coefficient_of_variation: float | None

    floor: float
    ceiling: float

    boom_rate: float
    bust_rate: float

    consistency_score: float | None
    performance_trend: float | None
    

def calculate_player_metrics(
    stats: pl.DataFrame,
    points_column: str = "calculated_fantasy_points",
    boom_threshold: float = 20.0,
    bust_threshold: float = 8.0
) -> PlayerMetrics:
    """
    Calculate performance metrics for one player
    during one NFL season.

    Args:
        stats: Weekly statistics for a single player.
        points_column: Column containing fantasy points.
        boom_threshold: Minimum points for a boom game.
        bust_threshold: Maximum points for a bust game.

    Returns:
        PlayerMetrics containing performance statistics.
    """

    # Validate required columns
    required_columns = ["week", points_column]

    missing_columns = [
        column for column in required_columns
        if column not in stats.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Validate boom and bust thresholds
    if bust_threshold >= boom_threshold:
        raise ValueError(
            "Bust threshold must be lower than boom threshold."
        )

    # Ensure chronological ordering
    stats = stats.sort("week")

    # Extract valid fantasy point values
    points = (
        stats[points_column]
        .cast(pl.Float64)
        .drop_nulls()
    )

    if len(points) == 0:
        raise ValueError(
            "No valid player statistics available."
        )

    if not points.is_finite().all():
        raise ValueError(
            "Fantasy points must contain finite values."
        )

    # Basic performance statistics
    games = len(points)
    total = points.sum()
    average = points.mean()

    # Recent performance
    last_3 = points.tail(3).mean()
    last_5 = points.tail(5).mean()

    # Distribution statistics
    median = points.median()
    highest = points.max()
    lowest = points.min()

    # Population standard deviation
    std_dev = points.std(ddof=0)

    # Historical floor and ceiling
    floor = points.quantile(
        0.20, interpolation="linear"
    )

    ceiling = points.quantile(
        0.80, interpolation="linear"
    )

    # Boom and bust percentages
    boom_rate = (
        (points >= boom_threshold).sum() / games
    ) * 100

    bust_rate = (
        (points <= bust_threshold).sum() / games
    ) * 100

    # Relative performance metrics
    if average > 0:
        cv = std_dev / average
        consistency = 100 / (1 + cv)

        trend = (
            (last_3 - average) / average
        ) * 100

    else:
        cv = None
        consistency = None
        trend = None

    # Return structured analytics
    return PlayerMetrics(
        games_recorded=games,
        total_points=total,
        points_per_game=average,
        last_3_average=last_3,
        last_5_average=last_5,
        median_points=median,
        highest_score=highest,
        lowest_score=lowest,
        standard_deviation=std_dev,
        coefficient_of_variation=cv,
        floor=floor,
        ceiling=ceiling,
        boom_rate=boom_rate,
        bust_rate=bust_rate,
        consistency_score=consistency,
        performance_trend=trend
    )