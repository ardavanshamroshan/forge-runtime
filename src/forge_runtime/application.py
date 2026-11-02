from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from forge_runtime.container import Container
from forge_runtime.provider import Provider

if TYPE_CHECKING:
    from fastapi import FastAPI


class Application(Container):
    def __init__(
        self,
        base_path: str | Path | None = None,
        providers: list[type[Provider] | tuple[type[Provider], Any]] | None = None,
    ) -> None:
        super().__init__()
        self.base_path = Path(base_path) if base_path else Path.cwd()
        self._provider_classes = providers or []
        self._providers: list[Provider] = []
        self._fastapi: FastAPI | None = None

        Container.set_instance(self)
        self.bind("app", self)
        self.bind("base_path", self.base_path)
        self.register_providers()
        self.boot_providers()

    def register_providers(self) -> None:
        instances: list[Provider] = []
        for item in self._provider_classes:
            config: dict[str, Any] | Any = {}
            if isinstance(item, tuple):
                provider_cls, config = item
            else:
                provider_cls = item
            if callable(config) and not isinstance(config, dict):
                config = config()
            if not isinstance(config, dict):
                config = {"value": config}
            provider = provider_cls(self, config=config)
            provider.register()
            instances.append(provider)
        self._providers = instances

    def boot_providers(self) -> None:
        for provider in self._providers:
            provider.boot()

    def use_fastapi(self, fastapi: FastAPI) -> Application:
        self._fastapi = fastapi
        self.bind("fastapi", fastapi)
        return self

    @property
    def fastapi(self) -> FastAPI:
        if self._fastapi is None:
            from fastapi import FastAPI

            self._fastapi = FastAPI()
            self.bind("fastapi", self._fastapi)
        return self._fastapi

    def include_router(self, router: Any, **kwargs: Any) -> Application:
        self.fastapi.include_router(router, **kwargs)
        return self

    def on_startup(self, func: Callable[..., Any]) -> Callable[..., Any]:
        self.fastapi.add_event_handler("startup", func)
        return func

    def on_shutdown(self, func: Callable[..., Any]) -> Callable[..., Any]:
        self.fastapi.add_event_handler("shutdown", func)
        return func

    def __call__(self, *args: Any, **kwargs: Any) -> FastAPI:
        return self.fastapi
