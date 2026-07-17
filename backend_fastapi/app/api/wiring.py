"""Composition root: the one place concrete repositories are wired into services.

Every route module imports `make_service`/`make_mutable_service` rather than
constructing SQLAlchemyRepository/ResourceService itself, so swapping the
storage implementation later touches this file only (DIP in practice, not
just in the abstract base classes).
"""

from app.core.config import get_settings
from app.core.database import Base
from app.repositories.base import SQLAlchemyRepository
from app.services.base import MutableResourceService, ResourceService

_settings = get_settings()


def make_service(model: type[Base], *, order_by: str, id_field: str | None = None) -> ResourceService:
    repository = SQLAlchemyRepository(model, order_by=order_by)
    return ResourceService(repository, max_page_size=_settings.max_page_size, id_field=id_field)


def make_mutable_service(model: type[Base], *, order_by: str, id_field: str) -> MutableResourceService:
    repository = SQLAlchemyRepository(model, order_by=order_by)
    return MutableResourceService(repository, max_page_size=_settings.max_page_size, id_field=id_field)
