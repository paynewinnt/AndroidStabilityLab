from __future__ import annotations

import sys
from pathlib import Path, PurePosixPath


def web_assets_root() -> Path:
    candidates: list[Path] = []
    bundle_root = getattr(sys, "_MEIPASS", None)
    if bundle_root:
        candidates.append(Path(str(bundle_root)) / "assets" / "web")
    candidates.extend(
        [
            Path(__file__).resolve().parents[2] / "assets" / "web",
            Path.cwd() / "assets" / "web",
        ]
    )
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()
    raise FileNotFoundError("Web portal assets directory is unavailable.")


def web_templates_root() -> Path:
    templates = web_assets_root() / "templates"
    if not templates.is_dir():
        raise FileNotFoundError("Web portal templates directory is unavailable.")
    return templates


def resolve_web_static_path(path_value: str) -> Path:
    relative = PurePosixPath(str(path_value or "").lstrip("/"))
    if not relative.parts or any(part in {"", ".", ".."} for part in relative.parts):
        raise ValueError("Invalid web static asset path.")
    static_root = (web_assets_root() / "static").resolve()
    resolved = static_root.joinpath(*relative.parts).resolve(strict=False)
    try:
        resolved.relative_to(static_root)
    except ValueError as exc:
        raise ValueError("Web static asset path is outside the asset root.") from exc
    return resolved


__all__ = ["resolve_web_static_path", "web_assets_root", "web_templates_root"]
