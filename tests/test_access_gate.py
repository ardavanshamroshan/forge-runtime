from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from forge_runtime import (
    AccessProvider,
    Application,
    AuthorizationError,
    Gate,
    InspectResult,
    Policy,
)
from forge_runtime.access import can as can_helper
from forge_runtime.container import Container


@dataclass
class User:
    id: int
    is_super_admin: bool = False


@dataclass
class Post:
    id: int
    author_id: int


class PostPolicy(Policy):
    def viewAny(self, user: User) -> bool:
        return True

    def view(self, user: User, post: Post) -> bool:
        return True

    def update(self, user: User, post: Post) -> bool:
        return user.id == post.author_id

    def delete(self, user: User, post: Post) -> InspectResult:
        if user.id == post.author_id:
            return InspectResult(allowed=True)
        return InspectResult(allowed=False, message="Not the author.")


class PermissionMap:
    def __init__(self, grants: set[str]) -> None:
        self.grants = grants

    def resolve(self, user: Any, ability: str, *arguments: Any) -> bool | None:
        return ability in self.grants


def test_policy_instance_and_class_targets() -> None:
    gate = Gate()
    gate.register(Post, PostPolicy)
    author = User(id=1)
    other = User(id=2)
    post = Post(id=10, author_id=1)

    assert gate.can(author, "update", post) is True
    assert gate.cannot(other, "update", post) is True
    assert gate.allows(author, "viewAny", Post) is True
    assert gate.denies(other, "update", post) is True


def test_dotted_ability_uses_resource_registry() -> None:
    gate = Gate()
    gate.register("posts", PostPolicy)
    assert gate.can(User(id=1), "posts.viewAny") is True
    assert gate.can(User(id=1), "posts.missing") is False


def test_before_callback_short_circuits() -> None:
    gate = Gate()
    gate.register(Post, PostPolicy)
    gate.before(lambda user, ability, args: True if user.is_super_admin else None)

    other = User(id=2, is_super_admin=True)
    post = Post(id=10, author_id=1)
    assert gate.can(other, "update", post) is True


def test_ability_resolver_fallback() -> None:
    gate = Gate(ability_resolver=PermissionMap({"users.viewAny"}))
    assert gate.can(User(id=1), "users.viewAny") is True
    assert gate.can(User(id=1), "users.delete") is False


def test_check_can_any_can_none() -> None:
    gate = Gate()
    gate.register(Post, PostPolicy)
    author = User(id=1)
    post = Post(id=10, author_id=1)

    assert gate.check(author, ["view", "update"], post) is True
    assert gate.check(author, "view", post) is True
    assert gate.can_any(author, ["delete", "missing"], post) is True
    assert gate.can_none(author, ["missing", "nope"], post) is True


def test_authorize_and_inspect() -> None:
    gate = Gate()
    gate.register(Post, PostPolicy)
    other = User(id=2)
    post = Post(id=10, author_id=1)

    result = gate.inspect(other, "delete", post)
    assert result.denied is True
    assert result.message == "Not the author."

    with pytest.raises(AuthorizationError, match="Not the author"):
        gate.authorize(other, "delete", post)


def test_access_provider_binds_gate() -> None:
    def before(user: Any, ability: str, arguments: tuple[Any, ...]) -> bool | None:
        return True if getattr(user, "is_super_admin", False) else None

    app = Application(
        providers=[
            (
                AccessProvider,
                {
                    "policies": {Post: PostPolicy, "posts": PostPolicy},
                    "before": before,
                    "ability_resolver": PermissionMap({"billing.manage"}),
                },
            )
        ]
    )
    gate: Gate = app.make("gate")
    assert gate.can(User(id=9, is_super_admin=True), "update", Post(id=1, author_id=1))
    assert gate.can(User(id=1), "billing.manage") is True
    assert can_helper(User(id=1), "posts.viewAny") is True
    assert Container.instance().make("gate") is gate


def test_string_resource_registration() -> None:
    gate = Gate()
    gate.register("posts", PostPolicy)
    assert gate.can(User(id=1), "viewAny", "posts") is True
