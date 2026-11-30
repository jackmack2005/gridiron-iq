
from fastapi import APIRouter

from app.schemas.system import ApplicationInfoResponse
from app.analytics.player_rankings import SUPPORTED_POSITIONS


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
