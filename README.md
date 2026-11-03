# forge-runtime

Thin Application / Provider / Container **runtime** for modular FastAPI apps. Project shape (console, modules, Alembic) lives in [forge-kit](https://github.com/ardavanshamroshan/forge-kit).

## Why

FastAPI apps need a clear boot story: logging, DB, Redis, routers, lifespan. Copy-pasting `create_app()` drifts. **forge-runtime** owns only:

1. **Container** — bind / resolve services  
2. **Provider** — `register()` then `boot()`  
3. **Application** — run providers and expose `fastapi`

## Layering

```text
forge-runtime     → boot primitives + optional DB/Redis providers
forge-kit         → init CLI + default app template on top of runtime
product app       → domain modules, secrets, Docker, CI
```

## Non-goals

- No project generator (see forge-kit)
- No domain models or auth
- No Masonite / Cleo / MCP
- Not a replacement for FastAPI itself

## Mental model

1. App constructs with a provider list  
2. Each provider `register()` binds services  
3. Each provider `boot()` wires side effects (mount routers, patch globals)  
4. ASGI entry is `application.fastapi`

## What it includes

| Piece | Role |
|-------|------|
| `Application` | Boot container + register/boot providers |
| `Container` | `bind` / `make` |
| `Provider` | Lifecycle base |
| `LoggingProvider` | stdlib logging |
| `FastAPIProvider` | FastAPI app + lifespan/routers |
| `SQLAlchemyProvider` | extras — async engine/session |
| `SoftDeletes` | extras — soft-delete mixin + global query scope |
| `RedisProvider` | extras — Redis factory |
| `module_registry` | JSON enable/disable helpers |

## Install

```bash
uv add forge-runtime
uv add "forge-runtime[sqlalchemy,redis]"

# editable
uv add --editable /path/to/forge-runtime
```

## Usage

```python
from pathlib import Path
from forge_runtime import Application, Provider
from forge_runtime.providers import LoggingProvider, FastAPIProvider

class PingProvider(Provider):
    def register(self) -> None:
        self.app.bind("ping", "pong")

application = Application(
    base_path=Path.cwd(),
    providers=[
        LoggingProvider,
        (PingProvider, {}),  # (ProviderClass, config dict|callable)
        (
            FastAPIProvider,
            {"title": "Demo", "version": "0.1.0", "debug": True},
        ),
    ],
)

assert application.make("ping") == "pong"
app = application.fastapi
```

Config may be a `dict` or a zero-arg callable returning a `dict`.

### LoggingProvider

```python
(LoggingProvider, {"level": "INFO", "format": "%(levelname)s %(message)s", "name": "app"})
```

Binds `logger`.

### FastAPIProvider

```python
(
    FastAPIProvider,
    {
        "title": "API",
        "version": "0.1.0",
        "debug": False,
        "lifespan": lifespan_cm,      # optional
        "on_startup": [hook],        # if lifespan omitted
        "on_shutdown": [hook],
        "routers": [router, (router, {"prefix": "/x"})],
    },
)
```

### SQLAlchemyProvider (`sqlalchemy` extra)

```python
(
    SQLAlchemyProvider,
    {
        "url": lambda: settings.database.database_url,
        "soft_deletes": True,  # default — install SoftDeletes scope on boot
    },
)
```

Binds `db_engine`, `db_session_factory`, `get_db`.  
On `boot()`, installs a Session-level soft-delete scope (`deleted_at IS NULL` on selects) unless `soft_deletes=False`.

### SoftDeletes (`sqlalchemy` extra)

Mixin for mapped models. Scope lives on Session execute (once at provider boot), not per repository.

```python
from forge_runtime.orm import SoftDeletes, with_trashed, only_trashed, without_trashed

class User(Base, TimestampMixin, SoftDeletes):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)

# soft delete / restore / hard delete
user.delete()                       # sets deleted_at (+ updated_at if present)
await session.commit()

user.restore()
await session.commit()

await user.force_delete(session)    # hard delete
await session.commit()

user.trashed                        # True if deleted_at is set

# queries (default = without trashed)
await session.scalars(select(User))
await session.scalars(with_trashed(select(User)))
await session.scalars(only_trashed(select(User)))
await session.scalars(without_trashed(select(User)))  # explicit default

# same options on execute / get
await session.get(User, id, execution_options={"with_trashed": True})
```

App owns the migration: add nullable `deleted_at`, and prefer partial unique indexes (`WHERE deleted_at IS NULL`) instead of plain unique on soft-deleted rows.  
Not included: model events / quiet variants.

### RedisProvider (`redis` extra)

```python
(
    RedisProvider,
    {
        "url": lambda: settings.redis.redis_url,
        "attach_to_app_state": False,  # app lifespan usually owns state.redis
    },
)
```

Binds `redis_factory`, `get_redis`.

### Module registry helpers

```python
from pathlib import Path
from forge_runtime.module_registry import list_modules, set_enabled, is_enabled

registry = Path("modules/_registry.json")
modules_dir = Path("modules")
list_modules(registry, modules_dir)
set_enabled(registry, modules_dir, "auth", True)
```

### ASGI

Apps should expose an HTTP front controller:

```bash
uvicorn public.index:app --reload
```

`public/index.py` loads `bootstrap/application.py` (where `Application` + providers live).  
forge-runtime itself is a library — it has no `public/` entry.

## Guidelines

**Do**

- Keep this package thin — boot only
- Prefer providers for logging / DB / Redis / FastAPI
- Pass URLs via config callables from app settings
- Put product routers/modules in the **app**
- Use optional extras so pure apps stay light

**Don't**

- Don't add Typer console, Alembic, or stubs here (forge-kit)
- Don't add auth/JWT/domain models
- Don't force every `Depends()` through the container

**Provider rules**

1. `register()` — bind only  
2. `boot()` — mount routers / side effects  
3. Order matters (DB/Redis before FastAPI lifespan that uses them)  
4. Stable bind names: `db_engine`, `redis_factory`, `fastapi`

## Develop

```bash
uv sync --extra sqlalchemy --extra redis --extra dev
uv run pytest
uv run ruff check src tests
```
