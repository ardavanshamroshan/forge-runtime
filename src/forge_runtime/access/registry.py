from __future__ import annotations

from typing import Any


class PolicyRegistry:
    """Map resource key or model type → Policy class (Laravel Gate::policy)."""

    def __init__(self) -> None:
        self._policies: dict[Any, type] = {}

    def register(self, resource: str | type, policy: type) -> None:
        self._policies[resource] = policy

    def get(self, resource: str | type) -> type | None:
        return self._policies.get(resource)

    def for_target(self, target: Any) -> type | None:
        """Resolve policy for a class, resource string, or model instance."""
        if isinstance(target, type):
            return self._policies.get(target) or self._policies.get(target.__name__)
        if isinstance(target, str):
            return self._policies.get(target)
        cls = type(target)
        return self._policies.get(cls) or self._policies.get(cls.__name__)

    def clear(self) -> None:
        self._policies.clear()
