from fastapi import APIRouter

from app.api.v1.endpoints import (
    system,
    players,
    rankings,
    comparisons
)


api_router = APIRouter()

api_router.include_router(system.router)
api_router.include_router(players.router)
api_router.include_router(rankings.router)
api_router.include_router(comparisons.router)