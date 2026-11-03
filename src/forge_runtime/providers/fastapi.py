from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from forge_runtime.provider import Provider


class FastAPIServiceProvider(Provider):
    provider_key = "fastapi"

    def register(self) -> None:
        title = self.config.get("title", "API")
        version = self.config.get("version", "0.1.0")
        debug = bool(self.config.get("debug", False))
        lifespan = self.config.get("lifespan")

        if lifespan is None:
            startup_hooks: list[Callable[[FastAPI], Any]] = list(
                self.config.get("on_startup", [])
            )
            shutdown_hooks: list[Callable[[FastAPI], Any]] = list(
                self.config.get("on_shutdown", [])
            )

            @asynccontextmanager
            async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
                for hook in startup_hooks:
                    result = hook(app)
                    if hasattr(result, "__await__"):
                        await result
                yield
                for hook in shutdown_hooks:
                    result = hook(app)
                    if hasattr(result, "__await__"):
                        await result

            lifespan = _lifespan

        fastapi = FastAPI(
            title=title,
            version=version,
            debug=debug,
            lifespan=lifespan,
            docs_url=self.config.get("docs_url", "/docs"),
            redoc_url=self.config.get("redoc_url", "/redoc"),
            openapi_url=self.config.get("openapi_url", "/openapi.json"),
        )
        self.app.use_fastapi(fastapi)
        self.app.bind("fastapi_config", self.config)

    def boot(self) -> None:
        routers = self.config.get("routers") or []
        for item in routers:
            if isinstance(item, tuple):
                router, kwargs = item
                self.app.include_router(router, **(kwargs or {}))
            else:
                self.app.include_router(item)
