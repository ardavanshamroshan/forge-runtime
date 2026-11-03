from __future__ import annotations

from typing import Any

from forge_runtime.access.gate import Gate
from forge_runtime.provider import Provider


class AccessServiceProvider(Provider):
    """Bind Gate on the container.

    Optional config:
    - ``ability_resolver``: AbilityResolver instance (or factory callable)
    - ``before``: before-callback or list of callbacks
    - ``policies``: ``dict[str | type, type]`` resource → Policy class
    """

    provider_key = "access"

    def register(self) -> None:
        gate = Gate()

        resolver = self._resolve_config_value(self.config.get("ability_resolver"))
        if resolver is not None:
            gate.set_ability_resolver(resolver)

        policies = self.config.get("policies") or {}
        if isinstance(policies, dict):
            for resource, policy in policies.items():
                gate.register(resource, policy)

        before = self.config.get("before")
        if before is not None:
            callbacks = before if isinstance(before, (list, tuple)) else [before]
            for callback in callbacks:
                gate.before(callback)

        self.app.singleton("gate", gate)

    @staticmethod
    def _resolve_config_value(value: Any) -> Any:
        if callable(value) and not isinstance(value, type):
            try:
                return value()
            except TypeError:
                return value
        return value
