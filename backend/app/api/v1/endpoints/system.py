
from fastapi import APIRouter

from app.api.dependencies import AnalyticsDependency

from app.analytics.player_rankings import (
    SUPPORTED_POSITIONS
)

from app.schemas.system import (
    ApplicationInfoResponse,
    CacheStatisticsResponse
)


router = APIRouter(tags=["System"])


@router.get(
    "/info",
    response_model=ApplicationInfoResponse
)
def get_application_info() -> ApplicationInfoResponse:
    """
    Retrieve general information about GridironIQ
    and its supported analytics features.
    """

    return ApplicationInfoResponse(
        name="GridironIQ",
        version="0.1.0",
        description="Fantasy football analytics platform",
        api_version="v1",
        supported_positions=list(SUPPORTED_POSITIONS),
        supported_scoring_formats=[
            "standard",
            "half_ppr",
            "full_ppr"
        ]
    )


@router.get(
    "/cache/stats",
    response_model=CacheStatisticsResponse
)
def get_cache_statistics(
    service: AnalyticsDependency
) -> CacheStatisticsResponse:
    """Retrieve internal cache performance statistics."""

    return CacheStatisticsResponse(
        **service.get_cache_stats()
    )