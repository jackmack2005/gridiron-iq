
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import (
    AnalyticsDependency,
    SeasonQuery,
    ScoringQuery,
    DEFAULT_SEASON
)

from app.schemas.analytics import (
    Position,
    ScoringFormat,
    RankingMetric,
    RankingsResponse
)


router = APIRouter(
    prefix="/rankings",
    tags=["Rankings"]
)


@router.get(
    "",
    response_model=RankingsResponse
)
def get_rankings(
    service: AnalyticsDependency,
    season: SeasonQuery = DEFAULT_SEASON,
    scoring_format: ScoringQuery = ScoringFormat.HALF_PPR,
    position: Position | None = None,
    sort_by: RankingMetric = RankingMetric.POINTS_PER_GAME,
    min_games: Annotated[
        int,
        Query(ge=1, le=18)
    ] = 5,
    limit: Annotated[
        int,
        Query(ge=1, le=200)
    ] = 10,
    descending: bool | None = None
):
    """Generate configurable fantasy football rankings."""

    players = service.get_rankings(
        season=season,
        scoring_format=scoring_format,
        position=position,
        sort_by=sort_by.value,
        min_games=min_games,
        limit=limit,
        descending=descending
    )

    return RankingsResponse(
        season=season,
        scoring_format=scoring_format,
        position=position,
        sort_by=sort_by,
        min_games=min_games,
        count=len(players),
        players=players
    )