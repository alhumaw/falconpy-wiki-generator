"""Extract per-operation OAuth scopes from the CrowdStrike Swagger spec via oastools."""
import json
import subprocess


def get_operation_scopes(spec_path: str, operation_id: str) -> list[str]:
    """Get the required scopes for a single operation from the Swagger spec.

    Shells out to: oastools walk operations --operationId <id> --detail --format json <spec>
    Returns list of scope strings, e.g. ['devices:read']
    """
    result = subprocess.run(
        ["oastools", "walk", "operations",
         "--operationId", operation_id,
         "--detail", "--format", "json", spec_path],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode != 0:
        return []

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return []

    op = data.get("operation", {})
    scopes = []
    for sec in op.get("security", []):
        for scheme, scope_list in sec.items():
            scopes.extend(scope_list)
    return scopes


def get_all_operation_scopes(spec_path: str) -> dict[str, list[str]]:
    """Extract scopes for ALL operations in the spec in a single pass.

    More efficient than calling get_operation_scopes per operation.
    Returns {operation_id: [scope_strings]}.

    Also builds a route-based index so callers can resolve scopes for
    operations whose source operationId doesn't match the spec's.
    Access via get_all_operation_scopes(path).route_scopes if needed,
    or use resolve_scopes() for automatic fallback.
    """
    result = subprocess.run(
        ["oastools", "walk", "operations",
         "--detail", "--format", "json", spec_path],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        return {}

    # oastools outputs one JSON object per operation (JSONL-like)
    decoder = json.JSONDecoder()
    buf = result.stdout
    idx = 0
    op_scopes = {}
    route_scopes = {}
    while idx < len(buf):
        stripped = buf[idx:].lstrip()
        if not stripped:
            break
        try:
            obj, end = decoder.raw_decode(stripped)
            idx = len(buf) - len(stripped) + end
            op = obj.get("operation", {})
            op_id = op.get("operationId")
            scopes = []
            for sec in op.get("security", []):
                for scheme, scope_list in sec.items():
                    scopes.extend(scope_list)
            if op_id:
                op_scopes[op_id] = scopes
            # Index by (method, normalized_path) for route-based fallback
            method = obj.get("method", "").upper()
            path = obj.get("path", "")
            if method and path and scopes:
                norm = _normalize_route(path)
                route_scopes[(method, norm)] = scopes
        except json.JSONDecodeError:
            break

    # Attach route index as an attribute on the dict
    op_scopes = _ScopesDict(op_scopes)
    op_scopes.route_scopes = route_scopes
    return op_scopes


class _ScopesDict(dict):
    """Dict subclass that carries a route_scopes attribute."""
    route_scopes: dict = {}


def _normalize_route(path: str) -> str:
    """Normalize a route for matching: strip path param patterns to {}."""
    import re
    # /aspm-api-gateway/api/v1/group/{ID:[0-9]+} -> /aspm-api-gateway/api/v1/group/{}
    return re.sub(r"\{[^}]*\}", "{}", path)
