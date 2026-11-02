# Guidelines — forge-runtime

## Do

- Keep this package **thin** — boot only
- Prefer providers for cross-cutting setup (logging, DB, Redis, FastAPI)
- Pass secrets/URLs via config callables reading app settings — never hardcode
- Put product routers/modules in the **app**, not here
- Use optional extras (`sqlalchemy`, `redis`) so pure apps stay light

## Don't

- Don't add Typer console, Alembic, or module stubs here (forge-kit)
- Don't add auth/JWT/domain models
- Don't reimplement FastAPI features
- Don't make every `Depends()` go through the container (rewrite not required)

## Provider rules

1. `register()` — bind only; no I/O that needs a live app if avoidable
2. `boot()` — mount routers, patch module-level aliases, attach hooks
3. Provider order matters (e.g. DB/Redis before FastAPI lifespan that uses them)
4. Name bindings consistently: `db_engine`, `redis_factory`, `fastapi`

## Versioning

- Semver once published
- Breaking bind-name changes = major
- New optional providers = minor

## Testing

- Unit-test Application + a tiny custom Provider
- Integration with SQLAlchemy/Redis belongs in apps or optional CI jobs
