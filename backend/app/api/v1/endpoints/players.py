
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import (
    AnalyticsDependency,
    SeasonQuery,
    ScoringQuery,
    DEFAULT_SEASON
)

from app.schemas.analytics import (
    ScoringFormat,
    Position,
    PlayerListResponse,
    PlayerDetailResponse,
    WeeklyPerformanceResponse
)


router = APIRouter(
    prefix="/players",
    tags=["Players"]
)


@router.get(
    "",
    response_model=PlayerListResponse
)
def list_players(
    service: AnalyticsDependency,
    season: SeasonQuery = DEFAULT_SEASON,
    scoring_format: ScoringQuery = ScoringFormat.HALF_PPR,
    search: Annotated[
        str | None,
        Query(max_length=100)
    ] = None,
    position: Position | None = None,
    offset: Annotated[
        int,
        Query(ge=0)
    ] = 0,
    limit: Annotated[
        int,
        Query(ge=1, le=200)
    ] = 50
):
    """Search and filter fantasy football players."""

    total, players = service.list_players(
        season=season,
        scoring_format=scoring_format,
        search=search,
        position=position,
        offset=offset,
        limit=limit
    )

    return PlayerListResponse(
        season=season,
        scoring_format=scoring_format,
        total=total,
        count=len(players),
        offset=offset,
        limit=limit,
        players=players
    )


@router.get(
    "/{player_id}",
    response_model=PlayerDetailResponse
)
def get_player(
    player_id: str,
    service: AnalyticsDependency,
    season: SeasonQuery = DEFAULT_SEASON,
    scoring_format: ScoringQuery = ScoringFormat.HALF_PPR
):
    """Retrieve detailed analytics for one player."""

    player = service.get_player(
        season=season,
        scoring_format=scoring_format,
        player_id=player_id
    )

    return PlayerDetailResponse(
        scoring_format=scoring_format,
        player=player
    )


@router.get(
    "/{player_id}/weekly",
    response_model=WeeklyPerformanceResponse
)
def get_weekly_performance(
    player_id: str,
    service: AnalyticsDependency,
    season: SeasonQuery = DEFAULT_SEASON,
    scoring_format: ScoringQuery = ScoringFormat.HALF_PPR
):
    """Retrieve a player's weekly fantasy performance."""

    player_name, games = service.get_weekly_performance(
        season=season,
        scoring_format=scoring_format,
        player_id=player_id
    )

    return WeeklyPerformanceResponse(
        player_id=player_id,
        player_name=player_name,
        season=season,
        scoring_format=scoring_format,
        games_recorded=len(games),
        games=games
    )