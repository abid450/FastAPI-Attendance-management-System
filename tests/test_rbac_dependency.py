import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.api.deps import require_permission


def test_permission_dependency_denies_missing_permission():
    dependency = require_permission("employee:read")
    db = SimpleNamespace(scalar=AsyncMock(return_value=None))
    user = SimpleNamespace(id=10)

    async def run():
        with pytest.raises(HTTPException) as error:
            await dependency(user=user, db=db)
        assert error.value.status_code == 403

    asyncio.run(run())


def test_permission_dependency_allows_matching_role_permission():
    dependency = require_permission("employee:read")
    db = SimpleNamespace(scalar=AsyncMock(return_value=10))
    user = SimpleNamespace(id=10)

    async def run():
        assert await dependency(user=user, db=db) is user

    asyncio.run(run())
