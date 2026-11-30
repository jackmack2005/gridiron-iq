
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.api.dependencies import (
    AnalyticsDependency,
    SeasonQuery,
    ScoringQuery,
    DEFAULT_SEASON
)

from app.schemas.analytics import (
    ScoringFormat,
    ComparisonResponse
)


router = APIRouter(
    prefix="/compare",
    tags=["Comparisons"]
)


@router.get(
    "",
    response_model=ComparisonResponse
)
def get_comparison(
    service: AnalyticsDependency,
    player_ids: Annotated[
        list[str],
        Query(
            min_length=2,
            max_length=10,
            description="NFL player IDs to compare"
        )
    ],
    season: SeasonQuery = DEFAULT_SEASON,
    scoring_format: ScoringQuery = ScoringFormat.HALF_PPR
):
    """Compare the analytics of multiple fantasy players."""

    if len(set(player_ids)) < 2:
        raise HTTPException(
            status_code=422,
            detail="At least two unique players are required."
        )

    players = service.get_comparison(
        season=season,
        scoring_format=scoring_format,
        player_ids=player_ids
    )

    return ComparisonResponse(
        season=season,
        scoring_format=scoring_format,
        count=len(players),
        players=players
    )