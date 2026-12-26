<div align="center">
  <img src="https://raw.githubusercontent.com/ardavanshamroshan/forge-runtime/main/.github/readme/banner.png" alt="Forge Runtime" width="100%">
</div>

<p align="center"><a href="#see-the-provider-lifecycle">Lifecycle</a> · <a href="#install">Install</a> · <a href="#usage">Usage</a> · <a href="#develop">Develop</a> · <a href="README.fa.md" lang="fa" dir="rtl">معرفی فارسی</a></p>

# Forge Runtime

I wrote the shared core for my Forge projects so each module can register services, resolve dependencies and enforce access rules. The container and provider lifecycle handle startup. Gate and Policy handle authorization. Optional components cover soft deletes, database connections and Redis.

A provider registers services in a container. Once every provider has registered, the application boots them.

Use [Forge Kit](https://github.com/ardavanshamroshan/forge-kit#create-a-project) to generate an application and [Forge Console](https://github.com/ardavanshamroshan/forge-console) to add modules.

## See the provider lifecycle

Can a provider use a service registered by a provider listed after it? The [lifecycle test](tests/test_provider_lifecycle.py) deliberately puts the consumer first. Try it with Python 3.12+ and uv from this checkout.

```bash
uv sync
uv run python -m unittest discover -s tests -v
```

The test should pass. Follow the two phases in the [application](src/forge_runtime/application.py) and trace the lookup into the [container](src/forge_runtime/container.py).

```text
register consumer → register dependency → boot consumer → boot dependency
```

The consumer can resolve the dependency in `boot()`. Moving that lookup to its own `register()` would make the result depend on provider order.

## Why

Shared startup logic keeps logging, connections and router initialization consistent across applications. The core pieces are listed below.

1. **Container** — bind / resolve services  
2. **Provider** — `register()` then `boot()`  
3. **Application** — run providers and expose `fastapi`  
4. **Gate / Policy** — authorization engine (not authentication)

## Layering

```text
forge-runtime     → boot + Gate/Policy + SoftDeletes + optional DB/Redis + lifespan hooks
forge-console     → Typer CLI (module / make / migrate / route) on runtime
forge-kit         → init CLI + default app template (runtime + console)
product app       → domain modules, JWT/login, role/permission schema, Docker, CI
```

| Layer | Owns |
|-------|------|
| Gate / Policy engine | **forge-runtime** `access/` |
| SoftDeletes mixin + scope | **forge-runtime** `orm/` |
| Login / JWT / User | product `modules/auth` |
| roles / permissions tables | product app + access module |

## Non-goals

- No project generator (see forge-kit)
- No Typer console / stubs / Alembic wrappers (see forge-console)
- No authentication / JWT / User models
- No roles/permissions tables or seeders (product RBAC)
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
| `LoggingServiceProvider` | stdlib logging |
| `FastAPIServiceProvider` | FastAPI app + lifespan/routers |
| `SQLAlchemyServiceProvider` | extras — async engine/session |
| `SoftDeletes` | extras — soft-delete mixin + global query scope |
| `RedisServiceProvider` | extras — Redis factory |
| `Gate` / `Policy` / `AccessServiceProvider` | authorization engine (no RBAC schema) |
| `EventBus` / `EventBusServiceProvider` | in-process typed event dispatch |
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
from forge_runtime.providers import LoggingServiceProvider, FastAPIServiceProvider

class PingServiceProvider(Provider):
    def register(self) -> None:
        self.app.bind("ping", "pong")

application = Application(
    base_path=Path.cwd(),
    providers=[
        LoggingServiceProvider,
        (PingServiceProvider, {}),  # (ProviderClass, config dict|callable)
        (
            FastAPIServiceProvider,
            {"title": "Demo", "version": "0.1.0", "debug": True},
        ),
    ],
)

assert application.make("ping") == "pong"
app = application.fastapi
```

Config may be a `dict` or a zero-arg callable returning a `dict`.

### LoggingServiceProvider

```python
(LoggingServiceProvider, {"level": "INFO", "format": "%(levelname)s %(message)s", "name": "app"})
```

Binds `logger`.

### FastAPIServiceProvider

```python
(
    FastAPIServiceProvider,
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

### SQLAlchemyServiceProvider (`sqlalchemy` extra)

```python
(
    SQLAlchemyServiceProvider,
    {
        "url": lambda: settings.database.database_url,
        "soft_deletes": True,  # default — install SoftDeletes scope on boot
        "on_boot": lambda app: db.configure(
            engine_obj=app.make("db_engine"),
            session_factory=app.make("db_session_factory"),
        ),
    },
)
```

Binds `db_engine`, `db_session_factory`, `get_db`.  
On `boot()`, installs soft-delete scope unless `soft_deletes=False`, then runs optional `on_boot(app)`.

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

### RedisServiceProvider (`redis` extra)

```python
(
    RedisServiceProvider,
    {
        "url": lambda: settings.redis.redis_url,
        "attach_to_app_state": False,  # app lifespan usually owns state.redis
    },
)
```

Binds `redis_factory`, `get_redis`.

### Lifespan hooks (compose via FastAPIServiceProvider)

One concern each. Wire with `on_startup` / `on_shutdown`:

```python
from forge_runtime import engine_shutdown, redis_shutdown, redis_startup

(FastAPIServiceProvider, {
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

### AccessServiceProvider (Gate / Policy)

Authorization framework only. Policies know nothing about the DB. String abilities
(e.g. `users.viewAny`) are decided by an app-bound `AbilityResolver` (permission
repository). JWT, roles, and seeders stay in the product app.

```python
from forge_runtime import AccessServiceProvider, Application, Gate, Policy

class PostPolicy(Policy):
    def viewAny(self, user) -> bool:
        return True

    def update(self, user, post) -> bool:
        return user.id == post.author_id

def super_admin(user, ability, arguments):
    return True if getattr(user, "is_super_admin", False) else None

application = Application(
    providers=[
        (
            AccessServiceProvider,
            {
                "policies": {Post: PostPolicy, "posts": PostPolicy},
                "before": super_admin,
                # "ability_resolver": PermissionRepository(),  # app-bound
            },
        ),
    ],
)

gate: Gate = application.make("gate")
gate.can(user, "update", post)           # Policy via model instance
gate.can(user, "viewAny", Post)          # Policy via model class
gate.can(user, "posts.viewAny")          # dotted resource.ability
gate.authorize(user, "update", post)     # raises AuthorizationError if denied
gate.inspect(user, "update", post)       # InspectResult(allowed, message)
gate.check(user, ["view", "update"], post)
gate.can_any(user, ["update", "delete"], post)
```

**Resolution order**

1. `before` callbacks — non-`None` short-circuits  
2. registered Policy (instance / class / `"resource.ability"`)  
3. `AbilityResolver.resolve(...)` if bound  
4. deny  

**Config keys**

| Key | Meaning |
|-----|---------|
| `policies` | `dict[str \| type, type]` resource → Policy class |
| `before` | callback or list — `(user, ability, args) -> bool \| None` |
| `ability_resolver` | instance or zero-arg factory implementing `resolve` |

Binds `gate`. Module helpers `can` / `cannot` / `allows` / `denies` / `authorize` /
`inspect` resolve the Gate from the Container.

**App wiring (product)**

```text
forge-runtime AccessServiceProvider
        ↑ bind Gate + optional resolver
app bootstrap
        gate.before(super_admin)
        gate.register("users", UserPolicy)
        ability_resolver = PermissionRepository
        ↑
modules/*/app/policies/
modules/access/   # roles, permissions, seed
modules/auth/     # JWT authentication
```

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

- Keep this package thin — boot + authorization engine + composable providers  
- Prefer providers for logging / DB / Redis / FastAPI / Gate  
- Pass URLs via config callables from app settings  
- Put product routers, JWT, and RBAC tables in the **app**  
- Use optional extras so pure apps stay light  

**Don't**

- Don't add Typer console, Alembic, or stubs here (forge-console / forge-kit)  
- Don't add JWT / login / role-permission schema here  
- Don't force every `Depends()` through the container  

**Provider rules**

1. `register()` — bind only  
2. `boot()` — mount routers / side effects / `on_boot`  
3. Order matters (DB/Redis before FastAPI lifespan that uses them)  
4. Stable bind names: `db_engine`, `redis_factory`, `fastapi`, `gate`  
5. Lifespan: `on_startup` / `on_shutdown` lists — one concern per hook

## Develop

```bash
uv sync --extra sqlalchemy --extra redis --extra dev
uv run ruff check src
```
