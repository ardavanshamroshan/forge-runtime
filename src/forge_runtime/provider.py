from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from forge_runtime.application import Application


class Provider:
    provider_key: str | None = None

    def __init__(self, application: Application, config: dict[str, Any] | None = None) -> None:
        self.app = application
        self.config = config or {}
        if self.provider_key is None:
            name = self.__class__.__name__
            for suffix in ("ServiceProvider", "Provider"):
                if name.endswith(suffix):
                    name = name[: -len(suffix)]
                    break
            self.provider_key = name.lower()

    def register(self) -> None:
        return None

    def boot(self) -> None:
        return None
