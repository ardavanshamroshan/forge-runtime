# forge-runtime

Thin Application / Provider / Container core for modular FastAPI apps.

Inspired by Laravel-style service providers and Startkit boot patterns — **without** ORM frameworks, Masonite, or app scaffolding. This package is the **runtime**. Project shape (console, modules, Alembic) lives in [`forge-kit`](https://github.com/ardavanshamroshan/forge-kit).

## What it is

| Piece | Role |
|-------|------|
| `Application` | Boot container + register/boot providers |
| `Container` | `bind` / `make` service locator |
| `Provider` | `register()` then `boot()` lifecycle |
| `LoggingProvider` | stdlib logging |
| `FastAPIProvider` | create FastAPI app + lifespan/routers |
| `SQLAlchemyProvider` | optional extras — async engine/session |
| `RedisProvider` | optional extras — Redis factory |
| `module_registry` | JSON enable/disable helpers for apps |

## Install

```bash
uv add forge-runtime
uv add "forge-runtime[sqlalchemy,redis]"
```

Editable (local monorepo):

```bash
uv add --editable /path/to/forge-runtime
```

## Quick usage

```python
from pathlib import Path
from forge_runtime import Application
from forge_runtime.providers import LoggingProvider, FastAPIProvider

application = Application(
    base_path=Path(__file__).resolve().parent.parent,
    providers=[
        LoggingProvider,
        (FastAPIProvider, {"title": "My API", "version": "0.1.0"}),
    ],
)

app = application.fastapi  # ASGI
```

## Docs

- [Introduction](docs/INTRODUCTION.md)
- [Usage](docs/USAGE.md)
- [Guidelines](docs/GUIDELINES.md)

## Develop

```bash
uv sync --extra sqlalchemy --extra redis --extra dev
uv run pytest
uv run ruff check src tests
```

## License

Proprietary / project-local until published.
