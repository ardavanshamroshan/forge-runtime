# forge-runtime

Thin Application / Provider / Container **runtime** for modular FastAPI apps.

Project scaffolding → [forge-kit](https://github.com/ardavanshamroshan/forge-kit).  
Shared Typer console → [forge-console](https://github.com/ardavanshamroshan/forge-console).

## Why

FastAPI apps need a clear boot story: logging, DB, Redis, routers, lifespan. Copy-pasting `create_app()` drifts. **forge-runtime** owns only:

1. **Container** — bind / resolve services  
2. **Provider** — `register()` then `boot()`  
3. **Application** — run providers and expose `fastapi`

## Layering

```text
forge-runtime     → boot primitives + optional DB/Redis providers
forge-console     → Typer CLI (module / make / migrate / route) on runtime
forge-kit         → init CLI + default app template (runtime + console)
product app       → domain modules, secrets, Docker, CI
```

## Non-goals

- No project generator (see forge-kit)
- No Typer console / stubs / Alembic wrappers (see forge-console)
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
| `RedisProvider` | extras — Redis factory |
| `module_registry` | JSON enable/disable helpers |
| `redis_startup` / `redis_shutdown` / `engine_shutdown` | composable FastAPI lifespan hooks |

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
        "on_boot": lambda app: db.configure(
            engine_obj=app.make("db_engine"),
            session_factory=app.make("db_session_factory"),
        ),
    },
)
```

Binds `db_engine`, `db_session_factory`, `get_db`.  
Optional `on_boot(app)` runs after register (e.g. patch app `database.connection`).

### RedisProvider (`redis` extra)

```python
(
    RedisProvider,
    {
        "url": lambda: settings.redis.redis_url,
        "attach_to_app_state": False,  # prefer explicit lifespan hooks
    },
)
```

Binds `redis_factory`, `get_redis`.

### Lifespan hooks (compose via FastAPIProvider)

One concern each. Wire with `on_startup` / `on_shutdown` (no combined blob):

```python
from forge_runtime import engine_shutdown, redis_shutdown, redis_startup

(FastAPIProvider, {
    "title": "API",
    "on_startup": [redis_startup()],
    "on_shutdown": [redis_shutdown(), engine_shutdown()],
})
```

| Hook | Job |
|------|-----|
| `redis_startup` | `app.state.redis = redis_factory()` |
| `redis_shutdown` | `await app.state.redis.aclose()` |
| `engine_shutdown` | `await db_engine.dispose()` |

### Module registry helpers

```python
from pathlib import Path
from forge_runtime.module_registry import list_modules, set_enabled, is_enabled

registry = Path("modules/_registry.json")
modules_dir = Path("modules")
list_modules(registry, modules_dir)
set_enabled(registry, modules_dir, "auth", True)
```

`forge-console` wraps these with app-root path defaults.

### ASGI

Apps should expose an HTTP front controller:

```bash
uvicorn public.index:app --reload
```

`public/index.py` loads `bootstrap/application.py` (where `Application` + providers live).  
forge-runtime itself is a library — it has no `public/` entry.

## Guidelines

**Do**

- Keep this package thin — boot + composable hooks only
- Prefer providers for logging / DB / Redis / FastAPI
- Pass URLs via config callables from app settings
- Keep lifespan hooks single-purpose; compose in `FastAPIProvider`
- Put product routers/modules in the **app**
- Use optional extras so pure apps stay light

**Don't**

- Don't add Typer console, Alembic wrappers, or stubs here (forge-console)
- Don't add project generators here (forge-kit)
- Don't glue Redis + DB into one lifespan helper
- Don't add auth/JWT/domain models
- Don't force every `Depends()` through the container

**Provider rules**

1. `register()` — bind only  
2. `boot()` — mount routers / side effects / `on_boot` callbacks  
3. Order matters (DB/Redis before FastAPI hooks that use them)  
4. Stable bind names: `db_engine`, `redis_factory`, `fastapi`  
5. Lifespan: `on_startup` / `on_shutdown` lists — one concern per hook

## Develop

```bash
uv sync --extra sqlalchemy --extra redis --extra dev
uv run pytest
uv run ruff check src tests
```
