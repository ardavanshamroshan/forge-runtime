# Usage — forge-runtime

## Application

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
        (PingProvider, {}),  # tuple = (ProviderClass, config dict|callable)
        (
            FastAPIProvider,
            {
                "title": "Demo",
                "version": "0.1.0",
                "debug": True,
            },
        ),
    ],
)

assert application.make("ping") == "pong"
app = application.fastapi
```

Config may be a `dict` or a zero-arg callable returning a `dict`.

## Built-in providers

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
        "lifespan": lifespan_cm,      # optional async context manager
        "on_startup": [hook],        # used if lifespan omitted
        "on_shutdown": [hook],
        "routers": [router, (router, {"prefix": "/x"})],
    },
)
```

Calls `application.use_fastapi(...)`.

### SQLAlchemyProvider (extra: `sqlalchemy`)

```python
(
    SQLAlchemyProvider,
    {
        "url": lambda: settings.database.database_url,
        # optional: engine_kwargs, session_kwargs, bind names
    },
)
```

Binds `db_engine`, `db_session_factory`, `get_db`.

### RedisProvider (extra: `redis`)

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

## Module registry helpers

```python
from pathlib import Path
from forge_runtime.module_registry import list_modules, set_enabled, is_enabled

registry = Path("modules/_registry.json")
modules_dir = Path("modules")

list_modules(registry, modules_dir)
set_enabled(registry, modules_dir, "auth", True)
is_enabled(registry, modules_dir, "auth")
```

Apps often wrap these with local paths (see forge-kit / Savad console).

## ASGI

```bash
uvicorn bootstrap.application:app --reload
# or
uvicorn path.to.module:application.fastapi --reload
```
