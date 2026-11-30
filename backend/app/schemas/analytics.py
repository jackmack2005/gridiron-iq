
from enum import Enum

from pydantic import BaseModel


class ScoringFormat(str, Enum):
    STANDARD = "standard"
    HALF_PPR = "half_ppr"
    FULL_PPR = "full_ppr"


class Position(str, Enum):
    QB = "QB"
    RB = "RB"
    WR = "WR"
    TE = "TE"


class RankingMetric(str, Enum):
    TOTAL_POINTS = "total_points"
    POINTS_PER_GAME = "points_per_game"
    LAST_3_AVERAGE = "last_3_average"
    LAST_5_AVERAGE = "last_5_average"
    MEDIAN_POINTS = "median_points"
    HIGHEST_SCORE = "highest_score"
    LOWEST_SCORE = "lowest_score"
    STANDARD_DEVIATION = "standard_deviation"
    COEFFICIENT_OF_VARIATION = "coefficient_of_variation"
    FLOOR = "floor"
    CEILING = "ceiling"
    BOOM_RATE = "boom_rate"
    BUST_RATE = "bust_rate"
    CONSISTENCY_SCORE = "consistency_score"
    PERFORMANCE_TREND = "performance_trend"


class PlayerSummary(BaseModel):
    player_id: str
    player_name: str
    position: Position
    season: int


class PlayerAnalytics(PlayerSummary):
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


class RankedPlayer(PlayerAnalytics):
    rank: int


class PlayerListResponse(BaseModel):
    season: int
    scoring_format: ScoringFormat

    total: int
    count: int
    offset: int
    limit: int

    players: list[PlayerSummary]


class PlayerDetailResponse(BaseModel):
    scoring_format: ScoringFormat
    player: PlayerAnalytics


class WeeklyPerformance(BaseModel):
    week: int
    opponent_team: str | None
    fantasy_points: float


class WeeklyPerformanceResponse(BaseModel):
    player_id: str
    player_name: str
    season: int
    scoring_format: ScoringFormat

    games_recorded: int
    games: list[WeeklyPerformance]


class RankingsResponse(BaseModel):
    season: int
    scoring_format: ScoringFormat
    position: Position | None
    sort_by: RankingMetric
    min_games: int
    count: int

    players: list[RankedPlayer]


class ComparisonResponse(BaseModel):
    season: int
    scoring_format: ScoringFormat
    count: int

    players: list[PlayerAnalytics]