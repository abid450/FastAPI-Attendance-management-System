"""Backward-compatible import for the versioned authentication router."""

from app.api.v1.routers.auth import router

__all__ = ["router"]