
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.schemas.system import HealthResponse

from app.services.analytics_service import (
    PlayerNotFoundError,
    SeasonDataUnavailableError
)


app = FastAPI(
    title="GridironIQ API",
    description=(
        "A fantasy football analytics platform providing "
        "player statistics, performance metrics, rankings "
        "and roster analysis."
    ),
    version="0.1.0"
)


@app.exception_handler(PlayerNotFoundError)
async def player_not_found_handler(
    request: Request,
    exc: PlayerNotFoundError
):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)}
    )


@app.exception_handler(SeasonDataUnavailableError)
async def season_unavailable_handler(
    request: Request,
    exc: SeasonDataUnavailableError
):
    return JSONResponse(
        status_code=503,
        content={"detail": str(exc)}
    )


@app.get("/", tags=["System"])
def root() -> dict[str, str]:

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

    return HealthResponse(
        status="ok",
        service="GridironIQ"
    )


app.include_router(
    api_router,
    prefix="/api/v1"
)