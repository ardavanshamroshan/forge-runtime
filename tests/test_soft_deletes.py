from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import DateTime, String, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from forge_runtime.orm import SoftDeletes, only_trashed, with_trashed
from forge_runtime.orm.soft_deletes import install_soft_delete_scope


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class User(Base, TimestampMixin, SoftDeletes):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)


@pytest.fixture
async def session() -> AsyncSession:
    install_soft_delete_scope()
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as db:
        yield db
    await engine.dispose()


@pytest.mark.asyncio
async def test_default_select_excludes_trashed(session: AsyncSession) -> None:
    alive = User(email="alive@example.com")
    gone = User(email="gone@example.com")
    session.add_all([alive, gone])
    await session.flush()
    gone.delete()
    await session.commit()

    rows = (await session.scalars(select(User))).all()
    assert [u.email for u in rows] == ["alive@example.com"]


@pytest.mark.asyncio
async def test_with_trashed_includes_all(session: AsyncSession) -> None:
    alive = User(email="alive@example.com")
    gone = User(email="gone@example.com")
    session.add_all([alive, gone])
    await session.flush()
    gone.delete()
    await session.commit()

    rows = (await session.scalars(with_trashed(select(User).order_by(User.id)))).all()
    assert [u.email for u in rows] == ["alive@example.com", "gone@example.com"]


@pytest.mark.asyncio
async def test_only_trashed(session: AsyncSession) -> None:
    alive = User(email="alive@example.com")
    gone = User(email="gone@example.com")
    session.add_all([alive, gone])
    await session.flush()
    gone.delete()
    await session.commit()

    rows = (await session.scalars(only_trashed(select(User)))).all()
    assert [u.email for u in rows] == ["gone@example.com"]
    assert rows[0].trashed is True


@pytest.mark.asyncio
async def test_restore(session: AsyncSession) -> None:
    user = User(email="x@example.com")
    session.add(user)
    await session.flush()
    user.delete()
    await session.commit()

    assert (await session.scalars(select(User))).all() == []

    loaded = (
        await session.scalars(only_trashed(select(User).where(User.email == "x@example.com")))
    ).one()
    loaded.restore()
    await session.commit()

    rows = (await session.scalars(select(User))).all()
    assert [u.email for u in rows] == ["x@example.com"]
    assert rows[0].trashed is False


@pytest.mark.asyncio
async def test_delete_touches_updated_at(session: AsyncSession) -> None:
    user = User(email="t@example.com", updated_at=datetime(2020, 1, 1, tzinfo=UTC))
    session.add(user)
    await session.flush()
    before = user.updated_at
    user.delete()
    assert user.trashed is True
    assert user.updated_at >= before
    assert user.deleted_at is not None


@pytest.mark.asyncio
async def test_force_delete(session: AsyncSession) -> None:
    user = User(email="hard@example.com")
    session.add(user)
    await session.commit()

    await user.force_delete(session)
    await session.commit()

    rows = (await session.scalars(with_trashed(select(User)))).all()
    assert rows == []


@pytest.mark.asyncio
async def test_session_get_respects_scope(session: AsyncSession) -> None:
    user = User(email="get@example.com")
    session.add(user)
    await session.commit()
    uid = user.id

    user.delete()
    await session.commit()
    # identity map would still return the instance without a DB round-trip
    session.expunge_all()

    assert await session.get(User, uid) is None
    found = await session.get(User, uid, execution_options={"with_trashed": True})
    assert found is not None
    assert found.email == "get@example.com"
