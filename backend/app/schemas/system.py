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