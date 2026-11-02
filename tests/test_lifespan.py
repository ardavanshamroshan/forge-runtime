from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI

from forge_runtime import Application, engine_shutdown, redis_shutdown, redis_startup
from forge_runtime.providers import FastAPIProvider


@pytest.mark.asyncio
async def test_redis_hooks_attach_and_close() -> None:
    redis = MagicMock()
    redis.aclose = AsyncMock()

    application = Application(
        providers=[(FastAPIProvider, {"title": "Life", "version": "0.0.1"})],
    )
    application.bind("redis_factory", lambda: redis)

    await redis_startup()(application.fastapi)
    assert application.fastapi.state.redis is redis

    await redis_shutdown()(application.fastapi)
    redis.aclose.assert_awaited_once()


@pytest.mark.asyncio
async def test_engine_shutdown_disposes() -> None:
    engine = MagicMock()
    engine.dispose = AsyncMock()

    application = Application(providers=[])
    application.bind("db_engine", engine)

    await engine_shutdown()(FastAPI())
    engine.dispose.assert_awaited_once()


@pytest.mark.asyncio
async def test_fastapi_provider_composes_hooks() -> None:
    redis = MagicMock()
    redis.aclose = AsyncMock()
    engine = MagicMock()
    engine.dispose = AsyncMock()

    application = Application(
        providers=[
            (
                FastAPIProvider,
                {
                    "title": "Compose",
                    "version": "0.0.1",
                    "on_startup": [redis_startup()],
                    "on_shutdown": [redis_shutdown(), engine_shutdown()],
                },
            ),
        ],
    )
    application.bind("redis_factory", lambda: redis)
    application.bind("db_engine", engine)

    lifespan = application.fastapi.router.lifespan_context
    async with lifespan(application.fastapi):
        assert application.fastapi.state.redis is redis

    redis.aclose.assert_awaited_once()
    engine.dispose.assert_awaited_once()
