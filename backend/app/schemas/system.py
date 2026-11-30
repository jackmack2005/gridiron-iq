from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str


class ApplicationInfoResponse(BaseModel):
    name: str
    version: str
    description: str
    api_version: str
    supported_positions: list[str]
    supported_scoring_formats: list[str]
    
class CacheLayerStats(BaseModel):
    hits: int
    misses: int
    evictions: int
    size: int
    max_size: int
    hit_rate: float


class CacheStatisticsResponse(BaseModel):
    raw_data: CacheLayerStats
    scored_data: CacheLayerStats
    analytics: CacheLayerStats