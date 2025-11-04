"""API v1 main router."""

from fastapi import APIRouter

try:
    from app.api.v1.endpoints import parse, schemas, export
except ModuleNotFoundError:
    from apps.api.app.api.v1.endpoints import parse, schemas, export

api_router = APIRouter()

# Include endpoint routers
api_router.include_router(parse.router, prefix="/parse", tags=["parse"])
api_router.include_router(schemas.router, prefix="/schemas", tags=["schemas"])
api_router.include_router(export.router, prefix="/export", tags=["export"])
