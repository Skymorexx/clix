"""API v1 routes."""

try:
    from app.api.v1.router import api_router
except ModuleNotFoundError:
    from apps.api.app.api.v1.router import api_router

__all__ = ["api_router"]
