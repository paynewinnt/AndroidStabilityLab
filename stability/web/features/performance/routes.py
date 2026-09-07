from __future__ import annotations

from typing import Any, Mapping

Response = tuple[int, str, bytes]


def handle_performance_get(
    app: Any,
    route: str,
    query: dict[str, list[str]],
    request_context: Mapping[str, Any],
) -> Response | None:
    if route == "/performance":
        if app._str_query(query, "view") == "trend":
            run_id = app._str_query(query, "run_id")
            if not run_id:
                raise ValueError("run_id is required.")
            payload = app._performance_payload(query, request_context=request_context, _trend_run_id=run_id)
            return app._html_response(200, app._render_performance_trend(payload))
        payload = app._performance_payload(query, request_context=request_context, _include_all_entries=False)
        return app._html_response(200, app._render_performance(payload))
    if route == "/api/performance":
        return app._json_response(200, app._performance_payload(query, request_context=request_context))
    return None
