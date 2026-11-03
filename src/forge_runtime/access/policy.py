from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


class Policy:
    """Base for resource policies.

    Subclasses expose ability methods (``viewAny``, ``update``, …).
    Policies hold no DB / role knowledge — app injects that via helpers if needed.
    """


@runtime_checkable
class AbilityResolver(Protocol):
    """App-bound resolver for string abilities (e.g. Spatie-like permissions).

    Return ``True`` / ``False`` to decide, or ``None`` for no opinion.
    """

    def resolve(self, user: Any, ability: str, *arguments: Any) -> bool | None: ...
