from __future__ import annotations

from functools import lru_cache
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .assets import web_templates_root


@lru_cache(maxsize=1)
def _template_environment() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(web_templates_root())),
        autoescape=select_autoescape(("html", "xml")),
        auto_reload=False,
        enable_async=False,
    )


def render_portal_template(template_name: str, **context: Any) -> str:
    return _template_environment().get_template(template_name).render(**context)


__all__ = ["render_portal_template"]
