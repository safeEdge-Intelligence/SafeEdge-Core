from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PageResponse(BaseModel, Generic[T]):
    """Uniform envelope every list endpoint returns."""

    items: list[T]
    total: int
    skip: int
    limit: int


class HealthStatus(BaseModel):
    status: str
    detail: str | None = None
