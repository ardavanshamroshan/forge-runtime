from __future__ import annotations

import json
from pathlib import Path


def default_registry(modules_dir: Path) -> dict:
    modules: dict[str, dict] = {}
    if modules_dir.exists():
        for path in sorted(modules_dir.iterdir()):
            if path.is_dir() and not path.name.startswith(("_", ".")):
                modules[path.name] = {"enabled": True}
    return {"modules": modules}


def load_registry(registry_path: Path, modules_dir: Path) -> dict:
    if not registry_path.exists():
        data = default_registry(modules_dir)
        save_registry(registry_path, modules_dir, data)
        return data
    return json.loads(registry_path.read_text(encoding="utf-8"))


def save_registry(registry_path: Path, modules_dir: Path, data: dict) -> None:
    modules_dir.mkdir(parents=True, exist_ok=True)
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def list_modules(registry_path: Path, modules_dir: Path) -> dict[str, dict]:
    data = load_registry(registry_path, modules_dir)
    disk: set[str] = set()
    if modules_dir.exists():
        disk = {
            path.name
            for path in modules_dir.iterdir()
            if path.is_dir() and not path.name.startswith(("_", "."))
        }
    modules = data.setdefault("modules", {})
    for name in disk:
        modules.setdefault(name, {"enabled": True})
    for name in list(modules):
        if name not in disk:
            modules.pop(name, None)
    save_registry(registry_path, modules_dir, data)
    return modules


def set_enabled(registry_path: Path, modules_dir: Path, name: str, enabled: bool) -> None:
    modules = list_modules(registry_path, modules_dir)
    if name not in modules:
        raise KeyError(f"Unknown module: {name}")
    modules[name]["enabled"] = enabled
    save_registry(registry_path, modules_dir, {"modules": modules})


def is_enabled(registry_path: Path, modules_dir: Path, name: str) -> bool:
    modules = list_modules(registry_path, modules_dir)
    entry = modules.get(name)
    if entry is None:
        return False
    return bool(entry.get("enabled", True))
