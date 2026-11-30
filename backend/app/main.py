
from fastapi import FastAPI

from app.api.v1.router import api_router
from app.schemas.system import HealthResponse


app = FastAPI(
    title="GridironIQ API",
    description=(
        "A fantasy football analytics platform providing "
        "player statistics, performance metrics, rankings "
        "and roster analysis."
    ),
    version="0.1.0"
)


@app.get("/", tags=["System"])
def root() -> dict[str, str]:
    """
    Return a welcome message and API documentation links.
    """

    return {
        "message": "Welcome to the GridironIQ API",
        "documentation": "/docs",
        "health": "/health",
        "api_info": "/api/v1/info"
    }


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"]
)
def health_check() -> HealthResponse:
    """
    Verify that the API server is running.
    """

    return HealthResponse(
        status="ok",
        service="GridironIQ"
    )


# Register version 1 API endpoints
app.include_router(
    api_router,
    prefix="/api/v1"
)