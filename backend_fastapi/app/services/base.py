"""Generic service layer sitting between routes (HTTP) and repositories (data access).

SRP: owns pagination-limit enforcement and shaping a list+total response —
none of that belongs in a route handler or a repository.
DIP: depends on AbstractRepository, so it works unchanged against any
repository implementation injected into it.
ISP: write operations live on the separate MutableResourceService below, so
the 15 read-only resources' services never carry create/update/delete.
"""

from datetime import datetime
from typing import Any, Generic, TypedDict, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.base import AbstractRepository, MutableRepository

ModelType = TypeVar("ModelType")


class Page(TypedDict, Generic[ModelType]):
    items: list[ModelType]
    total: int
    skip: int
    limit: int


class ResourceService(Generic[ModelType]):
    def __init__(self, repository: AbstractRepository[ModelType], max_page_size: int, id_field: str | None):
        self._repository = repository
        self._max_page_size = max_page_size
        self._id_field = id_field

    async def list_items(
        self,
        session: AsyncSession,
        *,
        skip: int,
        limit: int,
        filters: dict[str, Any] | None = None,
        time_range: tuple[str, datetime | None, datetime | None] | None = None,
    ) -> Page[ModelType]:
        capped_limit = min(limit, self._max_page_size)
        items = await self._repository.list(session, skip=skip, limit=capped_limit, filters=filters, time_range=time_range)
        total = await self._repository.count(session, filters=filters, time_range=time_range)
        return Page(items=items, total=total, skip=skip, limit=capped_limit)

    async def get_by_id(self, session: AsyncSession, item_id: Any) -> ModelType | None:
        if self._id_field is None:
            raise ValueError("This resource has no single-column identifier to fetch by")
        matches = await self._repository.list(session, skip=0, limit=1, filters={self._id_field: item_id}, time_range=None)
        return matches[0] if matches else None


class MutableResourceService(ResourceService[ModelType]):
    """Adds create/update/delete for the resources that need them.

    Deliberately a separate class rather than adding these methods to
    ResourceService itself — routes for the 15 read-only resources import
    ResourceService and never see a create/update/delete method to call.
    """

    def __init__(self, repository: MutableRepository[ModelType], max_page_size: int, id_field: str):
        super().__init__(repository, max_page_size, id_field)
        self._repository: MutableRepository[ModelType] = repository

    async def create_item(self, session: AsyncSession, values: dict[str, Any]) -> ModelType:
        return await self._repository.create(session, values)

    async def update_item(self, session: AsyncSession, item_id: Any, values: dict[str, Any]) -> ModelType | None:
        return await self._repository.update(session, item_id, values)

    async def delete_item(self, session: AsyncSession, item_id: Any) -> bool:
        return await self._repository.delete(session, item_id)
