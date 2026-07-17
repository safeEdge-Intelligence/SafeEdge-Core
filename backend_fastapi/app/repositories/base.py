"""Generic repository layer.

SOLID rationale:
  - SRP: a repository's only job is translating filter/pagination/write
    intent into a query and returning rows. No HTTP concerns, no business
    rules.
  - OCP: new resources are onboarded by instantiating SQLAlchemyRepository
    with a new model — this file never needs to change.
  - LSP: any AbstractRepository implementation (Postgres today, something
    else tomorrow) is interchangeable behind the same contract.
  - ISP: read-only resources depend on AbstractRepository (list, count)
    only. Resources that need writes depend on the separate MutableRepository
    interface (create, update, delete) — the 15 read-only resources are
    never forced to carry write methods they don't use.
  - DIP: services and routes depend on these abstractions, not on
    SQLAlchemy directly.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Base
from app.core.exceptions import IntegrityConflictError

ModelType = TypeVar("ModelType", bound=Base)


class AbstractRepository(ABC, Generic[ModelType]):
    """Read-only data-access contract."""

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


class MutableRepository(AbstractRepository[ModelType]):
    """Read-write data-access contract — a strict superset, only depended on
    by resources that actually need writes (ISP: everyone else keeps
    depending on the narrower AbstractRepository above).
    """

    @abstractmethod
    async def create(self, session: AsyncSession, values: dict[str, Any]) -> ModelType: ...

    @abstractmethod
    async def update(self, session: AsyncSession, id_value: Any, values: dict[str, Any]) -> ModelType | None: ...

    @abstractmethod
    async def delete(self, session: AsyncSession, id_value: Any) -> bool: ...


class SQLAlchemyRepository(MutableRepository[ModelType]):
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

    async def create(self, session: AsyncSession, values: dict[str, Any]) -> ModelType:
        instance = self._model(**values)
        session.add(instance)
        try:
            await session.commit()
        except IntegrityError as exc:
            await session.rollback()
            raise IntegrityConflictError(
                f"Could not create {self._model.__tablename__}: duplicate id or invalid reference"
            ) from exc
        await session.refresh(instance)
        return instance

    async def update(self, session: AsyncSession, id_value: Any, values: dict[str, Any]) -> ModelType | None:
        instance = await session.get(self._model, id_value)
        if instance is None:
            return None
        for field, value in values.items():
            setattr(instance, field, value)
        try:
            await session.commit()
        except IntegrityError as exc:
            await session.rollback()
            raise IntegrityConflictError(
                f"Could not update {self._model.__tablename__}: invalid reference"
            ) from exc
        await session.refresh(instance)
        return instance

    async def delete(self, session: AsyncSession, id_value: Any) -> bool:
        instance = await session.get(self._model, id_value)
        if instance is None:
            return False
        try:
            await session.delete(instance)
            await session.commit()
        except IntegrityError as exc:
            await session.rollback()
            raise IntegrityConflictError(
                f"Could not delete {self._model.__tablename__}: other rows still reference it"
            ) from exc
        return True
