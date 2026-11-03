from __future__ import annotations


class AuthorizationError(PermissionError):
    """Raised when Gate.authorize / InspectResult.authorize denies access."""

    def __init__(self, message: str = "This action is unauthorized.") -> None:
        super().__init__(message)
        self.message = message


class InspectResult:
    """Outcome of Gate.inspect — mirrors Laravel's Authorization Response."""

    __slots__ = ("allowed", "message")

    def __init__(self, allowed: bool, message: str | None = None) -> None:
        self.allowed = allowed
        self.message = message

    @property
    def denied(self) -> bool:
        return not self.allowed

    def authorize(self) -> None:
        if not self.allowed:
            raise AuthorizationError(self.message or "This action is unauthorized.")

    def __bool__(self) -> bool:
        return self.allowed

    def __repr__(self) -> str:
        return f"InspectResult(allowed={self.allowed!r}, message={self.message!r})"
