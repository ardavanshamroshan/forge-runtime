from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from forge_runtime.provider import Provider


class SQLAlchemyServiceProvider(Provider):
    """Bind async SQLAlchemy engine + session factory.

    Config:
      url: str | Callable[[], str]
      engine_kwargs: dict
      session_kwargs: dict
      bind_name: str (default "db_engine")
      session_bind_name: str (default "db_session_factory")
      dependency_bind_name: str (default "get_db")
      soft_deletes: bool (default True) — install SoftDeletes global scope on boot
      on_boot: Callable[[Application], None] — e.g. patch app database.connection
    """

    provider_key = "sqlalchemy"

    def register(self) -> None:
        url = self.config.get("url")
        if callable(url):
            url = url()
        if not url:
            raise ValueError("SQLAlchemyServiceProvider requires config['url']")

        engine_kwargs: dict[str, Any] = {"pool_pre_ping": True}
        engine_kwargs.update(self.config.get("engine_kwargs") or {})

        engine: AsyncEngine = create_async_engine(str(url), **engine_kwargs)
        session_kwargs: dict[str, Any] = {
            "class_": AsyncSession,
            "autoflush": False,
            "expire_on_commit": False,
        }
        session_kwargs.update(self.config.get("session_kwargs") or {})
        session_factory = async_sessionmaker(bind=engine, **session_kwargs)

        bind_name = self.config.get("bind_name", "db_engine")
        session_bind = self.config.get("session_bind_name", "db_session_factory")
        dep_bind = self.config.get("dependency_bind_name", "get_db")

        self.app.bind(bind_name, engine)
        self.app.bind(session_bind, session_factory)

        async def get_db() -> AsyncGenerator[AsyncSession, None]:
            async with session_factory() as session:
                yield session

        self.app.bind(dep_bind, get_db)
        self.app.bind("sqlalchemy", {"engine": engine, "session_factory": session_factory})

    def boot(self) -> None:
        if self.config.get("soft_deletes", True):
            from forge_runtime.orm.soft_deletes import install_soft_delete_scope

            install_soft_delete_scope()

        on_boot = self.config.get("on_boot")
        if callable(on_boot):
            on_boot(self.app)
