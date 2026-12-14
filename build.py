#!/usr/bin/env python3
"""Package self-contained vBook skins from ``skins/<id>/`` into ``dist/``.

Each skin directory under ``skins/<id>/`` must contain ``skin.json`` (with ``id``
matching the directory name) and its preview image(s). Development-only files
(``generate.py``, ``test.py``, ``spec.md``, Python bytecode, and OS metadata)
are excluded from the packaged archive.

Outputs:
    - ``dist/<id>.zip``: Deterministic archive with ``skin.json`` at the root.
    - ``dist/previews/<id>.<ext>``: Reading-page preview image.
    - ``dist/previews/<id>_app.<ext>``: Application preview image (if present).
    - ``catalog.json``: Store catalog generated at the repository root.

Usage:
    python build.py
"""
import json
import pathlib
import shutil
import sys
import zipfile

BASE_URL = "https://raw.githubusercontent.com/kychitoge/vbook-skin/main/dist/"
DEFAULT_AUTHOR = "kychitoge"
ROOT = pathlib.Path(__file__).resolve().parent
SKINS_DIR = ROOT / "skins"
OUT = ROOT / "dist"
CATALOG_PATH = ROOT / "catalog.json"

SKIP_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", "generate.py", "test.py", "spec.md"}
SKIP_DIRS = {"__pycache__", ".pytest_cache"}
SKIP_SUFFIXES = {".py", ".pyc", ".pyo"}


def is_runtime_file(path: pathlib.Path, skin_root: pathlib.Path) -> bool:
    """Return True when ``path`` belongs in the distributed skin archive."""
    if not path.is_file():
        return False
    rel = path.relative_to(skin_root)
    if any(part in SKIP_DIRS for part in rel.parts):
        return False
    if path.name in SKIP_NAMES or path.suffix.lower() in SKIP_SUFFIXES:
        return False
    return True


def package(src: pathlib.Path) -> dict:
    """Validate and package a single skin directory into ``dist/``."""
    skin = json.loads((src / "skin.json").read_text("utf-8"))
    skin_id = skin.get("id")
    if skin_id != src.name:
        sys.exit(f"{src}: skin id {skin_id!r} does not match directory name {src.name!r}")

    preview = src / skin.get("preview", "")
    if not skin.get("preview") or not preview.is_file():
        sys.exit(f"{src}: missing preview image referenced by 'preview'")

    app_preview = src / skin.get("appPreview", "")
    if isinstance(skin.get("app"), dict) and (not skin.get("appPreview") or not app_preview.is_file()):
        sys.exit(f"{src}: app skin is missing preview image referenced by 'appPreview'")

    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"{skin_id}.zip"

    # Fixed timestamp and sorted entries keep archives byte-for-byte deterministic.
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        files = sorted(p for p in src.rglob("*") if is_runtime_file(p, src))
        for path in files:
            info = zipfile.ZipInfo(path.relative_to(src).as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, path.read_bytes())

    previews = OUT / "previews"
    previews.mkdir(parents=True, exist_ok=True)
    preview_name = f"{skin_id}{preview.suffix}"
    shutil.copyfile(preview, previews / preview_name)

    app_preview_name = f"{skin_id}_app{app_preview.suffix}" if skin.get("appPreview") else ""
    if app_preview_name:
        shutil.copyfile(app_preview, previews / app_preview_name)

    version = skin.get("version", 1)
    return {
        "id": skin_id,
        "name": skin.get("name", {}),
        "description": skin.get("description", {}),
        "author": skin.get("author", DEFAULT_AUTHOR),
        "version": version,
        "minApp": skin.get("minApp", 1),
        "preview": f"{BASE_URL}previews/{preview_name}?v={version}",
        **({"appPreview": f"{BASE_URL}previews/{app_preview_name}?v={version}"} if app_preview_name else {}),
        "url": f"{BASE_URL}{skin_id}.zip?v={version}",
        "size": target.stat().st_size,
        "scopes": [
            scope
            for scope, present in (
                ("reader", "layers" in skin or "body" in skin or "reader" in skin or "app" not in skin),
                ("app", isinstance(skin.get("app"), dict)),
            )
            if present
        ],
    }


def main() -> None:
    """Package all skins under ``skins/`` and regenerate ``catalog.json``."""
    SKINS_DIR.mkdir(exist_ok=True)
    sources = sorted(p for p in SKINS_DIR.iterdir() if p.is_dir() and (p / "skin.json").is_file())
    items = [package(src) for src in sources]
    CATALOG_PATH.write_text(json.dumps({"skins": items}, indent=2, ensure_ascii=False) + "\n", "utf-8")
    if not items:
        print("No skins found in skins/. Wrote empty catalog.json.")
        return
    for item in items:
        print(f"{item['id']}: v{item['version']}, {item['size'] // 1024} KB")


if __name__ == "__main__":
    main()
