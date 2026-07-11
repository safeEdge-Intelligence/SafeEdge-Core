from fastapi import APIRouter

from app.api.routes import core, dataset, extended, health, scada, ai

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(core.router)
api_router.include_router(extended.router)
api_router.include_router(scada.router)
api_router.include_router(dataset.router)
api_router.include_router(ai.router)