from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from forge_runtime.access.policy import AbilityResolver
from forge_runtime.access.registry import PolicyRegistry
from forge_runtime.access.results import InspectResult

BeforeCallback = Callable[[Any, str, tuple[Any, ...]], bool | None]
PolicyFactory = Callable[[type], Any]


class Gate:
    """Authorization engine — Laravel-style Gate / Policy, no auth or RBAC tables."""

    def __init__(
        self,
        registry: PolicyRegistry | None = None,
        *,
        policy_factory: PolicyFactory | None = None,
        ability_resolver: AbilityResolver | None = None,
    ) -> None:
        self.registry = registry or PolicyRegistry()
        self._before: list[BeforeCallback] = []
        self._policy_factory: PolicyFactory = policy_factory or (lambda cls: cls())
        self._ability_resolver = ability_resolver

    def before(self, callback: BeforeCallback) -> None:
        """Register a global before hook (e.g. super_admin bypass).

        Callback: ``(user, ability, arguments) -> True | False | None``.
        Non-``None`` short-circuits the check.
        """
        self._before.append(callback)

    def set_ability_resolver(self, resolver: AbilityResolver | None) -> None:
        self._ability_resolver = resolver

    def set_policy_factory(self, factory: PolicyFactory) -> None:
        self._policy_factory = factory

    def register(self, resource: str | type, policy: type) -> None:
        self.registry.register(resource, policy)

    def can(self, user: Any, ability: str, *arguments: Any) -> bool:
        return self.inspect(user, ability, *arguments).allowed

    def cannot(self, user: Any, ability: str, *arguments: Any) -> bool:
        return not self.can(user, ability, *arguments)

    def allows(self, user: Any, ability: str, *arguments: Any) -> bool:
        return self.can(user, ability, *arguments)

    def denies(self, user: Any, ability: str, *arguments: Any) -> bool:
        return self.cannot(user, ability, *arguments)

    def check(self, user: Any, abilities: str | Sequence[str], *arguments: Any) -> bool:
        """True only if every ability is allowed (Laravel Gate::check)."""
        items = (abilities,) if isinstance(abilities, str) else abilities
        return all(self.can(user, ability, *arguments) for ability in items)

    def can_any(self, user: Any, abilities: Sequence[str], *arguments: Any) -> bool:
        return any(self.can(user, ability, *arguments) for ability in abilities)

    def can_none(self, user: Any, abilities: Sequence[str], *arguments: Any) -> bool:
        return not self.can_any(user, abilities, *arguments)

    def authorize(self, user: Any, ability: str, *arguments: Any) -> None:
        self.inspect(user, ability, *arguments).authorize()

    def inspect(self, user: Any, ability: str, *arguments: Any) -> InspectResult:
        args = tuple(arguments)

        for callback in self._before:
            decided = callback(user, ability, args)
            if decided is not None:
                return self._to_result(decided)

        policy_result = self._call_policy(user, ability, args)
        if policy_result is not None:
            return self._to_result(policy_result)

        if self._ability_resolver is not None:
            resolved = self._ability_resolver.resolve(user, ability, *args)
            if resolved is not None:
                return self._to_result(resolved)

        return InspectResult(allowed=False)

    def _call_policy(self, user: Any, ability: str, arguments: tuple[Any, ...]) -> Any | None:
        policy_cls: type | None = None
        method_name = ability
        call_args: tuple[Any, ...] = ()

        if arguments:
            target = arguments[0]
            policy_cls = self.registry.for_target(target)
            if isinstance(target, type) or isinstance(target, str):
                call_args = arguments[1:]
            else:
                call_args = arguments
        elif "." in ability:
            resource, method_name = ability.split(".", 1)
            policy_cls = self.registry.get(resource)

        if policy_cls is None:
            return None

        policy = self._policy_factory(policy_cls)
        method = getattr(policy, method_name, None)
        if not callable(method):
            return None

        return method(user, *call_args)

    @staticmethod
    def _to_result(value: Any) -> InspectResult:
        if isinstance(value, InspectResult):
            return value
        if value is True:
            return InspectResult(allowed=True)
        if value is False:
            return InspectResult(allowed=False)
        if isinstance(value, str):
            return InspectResult(allowed=False, message=value)
        return InspectResult(allowed=bool(value))


def can(user: Any, ability: str, *arguments: Any) -> bool:
    return _gate().can(user, ability, *arguments)


def cannot(user: Any, ability: str, *arguments: Any) -> bool:
    return _gate().cannot(user, ability, *arguments)


def allows(user: Any, ability: str, *arguments: Any) -> bool:
    return _gate().allows(user, ability, *arguments)


def denies(user: Any, ability: str, *arguments: Any) -> bool:
    return _gate().denies(user, ability, *arguments)


def authorize(user: Any, ability: str, *arguments: Any) -> None:
    _gate().authorize(user, ability, *arguments)


def inspect(user: Any, ability: str, *arguments: Any) -> InspectResult:
    return _gate().inspect(user, ability, *arguments)


def _gate() -> Gate:
    from forge_runtime.container import Container

    return Container.instance().make("gate")


__all__ = [
    "BeforeCallback",
    "Gate",
    "PolicyFactory",
    "allows",
    "authorize",
    "can",
    "cannot",
    "denies",
    "inspect",
]
