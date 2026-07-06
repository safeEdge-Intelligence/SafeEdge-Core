"""Generic repository layer.

SOLID rationale:
  - SRP: a repository's only job is translating filter/pagination intent
    into a query and returning rows. No HTTP concerns, no business rules.
  - OCP: new resources are onboarded by instantiating SQLAlchemyRepository
    with a new model — this file never needs to change.
  - LSP: any AbstractRepository implementation (Postgres today, something
    else tomorrow) is interchangeable behind the same contract.
  - ISP: the interface exposes exactly two operations callers need
    (list, count) — nothing speculative.
  - DIP: services and routes depend on AbstractRepository, not on
    SQLAlchemy directly.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class AbstractRepository(ABC, Generic[ModelType]):
    """Data-access contract that every concrete repository must satisfy."""

    @abstractmethod
    async def list(
        self,
        session: AsyncSession,
        *,
        skip: int,
        limit: int,
        filters: dict[str, Any],
        time_range: tuple[str, datetime | None, datetime | None] | None,
    ) -> list[ModelType]: ...

    @abstractmethod
    async def count(
        self,
        session: AsyncSession,
        *,
        filters: dict[str, Any],
        time_range: tuple[str, datetime | None, datetime | None] | None,
    ) -> int: ...


class SQLAlchemyRepository(AbstractRepository[ModelType]):
    """Concrete repository backed by SQLAlchemy Core/ORM, parameterized by model."""

    def __init__(self, model: type[ModelType], order_by: str):
        self._model = model
        self._order_by_column = getattr(model, order_by)

    def _base_query(self, filters: dict[str, Any], time_range: tuple[str, datetime | None, datetime | None] | None):
        query = select(self._model)
        for field, value in filters.items():
            if value is not None:
                query = query.where(getattr(self._model, field) == value)
        if time_range is not None:
            field_name, since, until = time_range
            column = getattr(self._model, field_name)
            if since is not None:
                query = query.where(column >= since)
            if until is not None:
                query = query.where(column <= until)
        return query

    async def list(
        self,
        session: AsyncSession,
        *,
        skip: int = 0,
        limit: int = 100,
        filters: dict[str, Any] | None = None,
        time_range: tuple[str, datetime | None, datetime | None] | None = None,
    ) -> list[ModelType]:
        query = self._base_query(filters or {}, time_range)
        query = query.order_by(self._order_by_column.desc()).offset(skip).limit(limit)
        result = await session.execute(query)
        return list(result.scalars().all())

    async def count(
        self,
        session: AsyncSession,
        *,
        filters: dict[str, Any] | None = None,
        time_range: tuple[str, datetime | None, datetime | None] | None = None,
    ) -> int:
        query = self._base_query(filters or {}, time_range)
        count_query = select(func.count()).select_from(query.subquery())
        result = await session.execute(count_query)
        return int(result.scalar_one())
