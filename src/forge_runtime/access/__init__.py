from forge_runtime.access.gate import (
    Gate,
    allows,
    authorize,
    can,
    cannot,
    denies,
    inspect,
)
from forge_runtime.access.policy import AbilityResolver, Policy
from forge_runtime.access.provider import AccessServiceProvider
from forge_runtime.access.registry import PolicyRegistry
from forge_runtime.access.results import AuthorizationError, InspectResult

__all__ = [
    "AbilityResolver",
    "AccessServiceProvider",
    "AuthorizationError",
    "Gate",
    "InspectResult",
    "Policy",
    "PolicyRegistry",
    "allows",
    "authorize",
    "can",
    "cannot",
    "denies",
    "inspect",
]
