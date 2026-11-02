from __future__ import annotations

from typing import Any


class Container:
    _instance: Container | None = None

    def __init__(self) -> None:
        self.objects: dict[Any, Any] = {}

    @classmethod
    def set_instance(cls, instance: Container) -> None:
        cls._instance = instance

    @classmethod
    def instance(cls) -> Container:
        if cls._instance is None:
            raise RuntimeError("Container not initialized")
        return cls._instance

    def bind(self, name: Any, obj: Any) -> None:
        self.objects[name] = obj

    def singleton(self, name: Any, obj: Any) -> None:
        self.bind(name, obj)

    def make(self, name: Any, default: Any = None) -> Any:
        if name in self.objects:
            return self.objects[name]
        if default is not None:
            return default
        raise KeyError(f"No binding for {name!r}")

    def bound(self, name: Any) -> bool:
        return name in self.objects
