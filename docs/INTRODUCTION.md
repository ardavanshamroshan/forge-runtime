# Introduction — forge-runtime

## Why

FastAPI apps need a clear boot story: logging, DB, Redis, routers, lifespan. Copy-pasting `create_app()` across projects drifts. **forge-runtime** is a tiny shared library that owns only:

1. **Container** — bind and resolve services
2. **Provider** — register then boot
3. **Application** — run providers and expose `fastapi`

Everything else (folder layout, Typer console, Alembic, module stubs) belongs in **forge-kit** or in the product app (e.g. Savad).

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

Same idea as Laravel service providers:

1. App constructs with a provider list
2. Each provider `register()` binds services
3. Each provider `boot()` wires side effects (mount routers, patch module globals)
4. ASGI entry is `application.fastapi`
