from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_session

_settings = get_settings()

SessionDep = Annotated[AsyncSession, Depends(get_session)]


class PaginationParams:
    """Shared skip/limit query contract for every list endpoint."""

    def __init__(
        self,
        skip: int = Query(0, ge=0, description="Rows to skip"),
        limit: int = Query(
            _settings.default_page_size,
            ge=1,
            le=_settings.max_page_size,
            description="Max rows to return",
        ),
    ):
        self.skip = skip
        self.limit = limit


PaginationDep = Annotated[PaginationParams, Depends(PaginationParams)]
