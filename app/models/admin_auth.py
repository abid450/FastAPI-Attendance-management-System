"""Compatibility import; SQLAdmin authentication lives in app.admin.authentication."""

from app.admin.authentication import AdminAuth

__all__ = ["AdminAuth"]