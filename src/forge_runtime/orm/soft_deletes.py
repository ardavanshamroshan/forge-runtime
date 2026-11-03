"""Soft-delete mixin + Session-level global scope for SQLAlchemy 2.

MVP: scope + delete / restore / force_delete / trashed / with_trashed.
Model events deferred.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, event
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import (
    Mapped,
    Session,
    mapped_column,
    with_loader_criteria,
)

_SCOPE_INSTALLED = False

WITH_TRASHED = "with_trashed"
ONLY_TRASHED = "only_trashed"


def _deleted_at_column(cls: type[Any]) -> Any:
    name = getattr(cls, "DELETED_AT", "deleted_at")
    return getattr(cls, name)


class SoftDeletes:
    """Mixin: nullable deleted_at + soft/restore/force helpers.

    Inherit on mapped models::

        class User(Base, TimestampMixin, SoftDeletes):
            ...
    """

    DELETED_AT: str = "deleted_at"

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )

    @property
    def trashed(self) -> bool:
        return self.deleted_at is not None

    def delete(self) -> None:
        """Soft-delete: set deleted_at (+ updated_at if present). Caller flushes/commits."""
        now = datetime.now(UTC)
        self.deleted_at = now
        if hasattr(self, "updated_at"):
            self.updated_at = now

    def restore(self) -> None:
        """Clear deleted_at. Caller flushes/commits."""
        self.deleted_at = None

    async def force_delete(self, session: AsyncSession) -> None:
        """Hard delete via session. Caller commits."""
        await session.delete(self)


def with_trashed(statement: Any) -> Any:
    """Include soft-deleted rows."""
    return statement.execution_options(**{WITH_TRASHED: True})


def only_trashed(statement: Any) -> Any:
    """Only soft-deleted rows."""
    return statement.execution_options(**{WITH_TRASHED: True, ONLY_TRASHED: True})


def without_trashed(statement: Any) -> Any:
    """Exclude soft-deleted rows (default behavior)."""
    return statement.execution_options(**{WITH_TRASHED: False, ONLY_TRASHED: False})


def install_soft_delete_scope() -> None:
    """Register global soft-delete filter on Session.do_orm_execute (idempotent).

    Call once from SQLAlchemyServiceProvider.boot / app bootstrap — not per repository.
    """
    global _SCOPE_INSTALLED
    if _SCOPE_INSTALLED:
        return

    @event.listens_for(Session, "do_orm_execute")
    def _soft_delete_scope(execute_state: Any) -> None:
        if not execute_state.is_select:
            return

        opts = execute_state.execution_options
        if opts.get(ONLY_TRASHED):
            execute_state.statement = execute_state.statement.options(
                with_loader_criteria(
                    SoftDeletes,
                    lambda cls: _deleted_at_column(cls).is_not(None),
                    include_aliases=True,
                )
            )
            return

        if opts.get(WITH_TRASHED):
            return

        execute_state.statement = execute_state.statement.options(
            with_loader_criteria(
                SoftDeletes,
                lambda cls: _deleted_at_column(cls).is_(None),
                include_aliases=True,
            )
        )

    _SCOPE_INSTALLED = True
