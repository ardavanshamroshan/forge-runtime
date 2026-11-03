"""Composable FastAPI lifespan hooks for forge apps.

Each helper does one job. Compose via FastAPIServiceProvider:

    (FastAPIServiceProvider, {
        "on_startup": [redis_startup()],
        "on_shutdown": [redis_shutdown(), engine_shutdown()],
    })
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

from forge_runtime.container import Container

if TYPE_CHECKING:
    from fastapi import FastAPI

    from forge_runtime.application import Application

Hook = Callable[["FastAPI"], Awaitable[None] | None]


def _container(application: Application | None) -> Any:
    return application if application is not None else Container.instance()


def redis_startup(
    application: Application | None = None,
    *,
    redis_bind: str = "redis_factory",
) -> Hook:
    """Attach a Redis client to ``app.state.redis``."""

    async def hook(app: FastAPI) -> None:
        create_redis = _container(application).make(redis_bind)
        app.state.redis = create_redis()

    return hook


def redis_shutdown(
    application: Application | None = None,
) -> Hook:
    """Close ``app.state.redis`` if present."""

    async def hook(app: FastAPI) -> None:
        redis = getattr(app.state, "redis", None)
        if redis is not None:
            await redis.aclose()

    return hook


def engine_shutdown(
    application: Application | None = None,
    *,
    engine_bind: str = "db_engine",
) -> Hook:
    """Dispose the SQLAlchemy async engine."""

    async def hook(app: FastAPI) -> None:
        container = _container(application)
        if not container.bound(engine_bind):
            return
        engine = container.make(engine_bind)
        await engine.dispose()

    return hook
