
from datetime import date
from typing import Annotated

from fastapi import Depends, Query

from app.schemas.analytics import ScoringFormat

from app.services.analytics_service import (
    AnalyticsService
)

from app.db.repositories.nfl_repository import (
    load_stored_player_stats
)


today = date.today()

CURRENT_SEASON = (
    today.year
    if today.month >= 9
    else today.year - 1
)

DEFAULT_SEASON = CURRENT_SEASON - 1


# Use PostgreSQL as the application's
# primary source of NFL statistics.

analytics_service = AnalyticsService(
    data_loader=load_stored_player_stats
)


def get_analytics_service() -> AnalyticsService:
    """Provide the shared analytics service."""

    return analytics_service


AnalyticsDependency = Annotated[
    AnalyticsService,
    Depends(get_analytics_service)
]


SeasonQuery = Annotated[
    int,
    Query(
        ge=1999,
        le=CURRENT_SEASON,
        description="NFL season to analyze"
    )
]


ScoringQuery = Annotated[
    ScoringFormat,
    Query(
        description="Fantasy football scoring format"
    )
]
