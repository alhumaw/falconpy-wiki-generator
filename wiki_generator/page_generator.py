"""Generate complete wiki markdown pages from source data and scope information."""
from wiki_generator.constants import (
    CS_LOGO_URL,
    SUBREDDIT_BADGE,
    UBER_CLASS_SUPPORT_BADGE,
    SERVICE_CLASS_SUPPORT_BADGE,
    VERSION_BADGE_URL,
    CREDENTIAL_WARNING,
    HTTP_METHOD_BADGES,
    SERVICE_BADGE_YES,
    UBER_BADGE_YES,
    UBER_BADGE_NO,
    UBER_BADGE_REQUIRED,
    scope_badge,
    param_badge,
)


# Type map from endpoint param definitions to wiki display types
_TYPE_MAP = {
    "string": "_string_",
    "integer": "_integer_",
    "boolean": "_boolean_",
    "array": "_list_",
    "object": "_dictionary_",
}


def _resolve_scopes(op_id: str, scopes_map: dict, aliases: dict, op: dict = None) -> list:
    """Resolve scopes for an operation, falling back through aliases then route.

    Lookup order:
    1. Direct operationId match in scopes_map
    2. Sibling alias that shares the same PEP8 method name
    3. Route-based match (HTTP method + path) if scopes_map has route_scopes
    """
    scopes = scopes_map.get(op_id)
    if scopes:
        return scopes
    # Find this op's PEP8 name, then check sibling aliases
    pep8_name = aliases.get(op_id)
    if pep8_name:
        for other_id, other_pep8 in aliases.items():
            if other_pep8 == pep8_name and other_id != op_id:
                scopes = scopes_map.get(other_id)
                if scopes:
                    return scopes
    # Fall back to route-based match
    route_scopes = getattr(scopes_map, "route_scopes", {})
    if route_scopes and op:
        import re
        method = op.get("http_method", "").upper()
        route = op.get("route", "")
        norm = re.sub(r"\{[^}]*\}", "{}", route)
        scopes = route_scopes.get((method, norm))
        if scopes:
            return scopes
    return []


def _param_type_display(param: dict) -> str:
    """Convert a parameter's type to wiki display format."""
    t = param.get("type", "string")
    return _TYPE_MAP.get(t, f"_{t}_")


def _param_example_value(param: dict) -> str:
    """Generate an example value for a parameter in code examples."""
    t = param.get("type", "string")
    if t == "string":
        return '"string"'
    if t == "integer":
        return "integer"
    if t == "boolean":
        return "boolean"
    if t == "array":
        return '["string"]'
    if t == "object":
        return "{}"
    return '"string"'


def generate_page_header(class_name: str, version: str = "latest") -> str:
    """Generate the wiki page header with badges."""
    lines = [
        f"![CrowdStrike Falcon]({CS_LOGO_URL})",
        SUBREDDIT_BADGE,
        "",
        f"# Using the {class_name} service collection",
        UBER_CLASS_SUPPORT_BADGE,
        SERVICE_CLASS_SUPPORT_BADGE,
        f"![Documentation Version]({VERSION_BADGE_URL})",
        f"![Page Updated](https://img.shields.io/badge/Page_Updated-{version}-19F?logo=gitbook&logoColor=white)",
        "",
    ]
    return "\n".join(lines)


def generate_toc_entry(op_id: str, pep8_name: str, description: str) -> str:
    """Generate a single TOC row."""
    anchor = op_id.lower()
    return (
        f"| <table><tr><td colspan='2'>__[{op_id}](#{anchor})__</td></tr>"
        f"<tr><td>PEP 8</td><td>[{pep8_name}](#{anchor})</td></tr></table>"
        f" | {description} |"
    )


def generate_toc(operations: list[dict], aliases: dict) -> str:
    """Generate the Table of Contents section."""
    lines = [
        "## Table of Contents",
        "| Operation ID | Description |",
        "| :--- | :--- |",
    ]
    for op in operations:
        op_id = op["operation_id"]
        pep8_name = aliases.get(op_id, op_id)
        if pep8_name is None:
            pep8_name = op_id
        lines.append(generate_toc_entry(op_id, pep8_name, op["description"]))
    return "\n".join(lines)


def _classify_params(params: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split params into query/path and body params."""
    query_path = []
    body = []
    for p in params:
        if p.get("in") == "body":
            body.append(p)
        else:
            query_path.append(p)
    return query_path, body


def generate_param_table(params: list[dict], http_method: str) -> str:
    """Generate the keyword arguments table for an operation."""
    lines = [
        "#### Keyword Arguments",
        "| Name | Service  |  Uber  | Type  | Data type | Description |",
        "| :---- | :---: | :---: | :---- | :-------- | :---------- |",
    ]

    query_path, body_params = _classify_params(params)

    # Query/path parameters: Service=Yes, Uber=Yes
    for p in query_path:
        name = p.get("name", "")
        param_in = p.get("in", "query")
        dtype = _param_type_display(p)
        desc = p.get("description", "")
        svc_badge = param_badge(SERVICE_BADGE_YES)
        uber_badge = param_badge(UBER_BADGE_YES)
        lines.append(f"| __{name}__ | {svc_badge} | {uber_badge} | {param_in} | {dtype} | {desc} |")

    # Body parameters: Service=Yes, Uber=No (inactive)
    for p in body_params:
        name = p.get("name", "")
        dtype = _param_type_display(p)
        desc = p.get("description", "")
        svc_badge = param_badge(SERVICE_BADGE_YES)
        uber_badge = param_badge(UBER_BADGE_NO)
        lines.append(f"| __{name}__ | {svc_badge} | {uber_badge} | body | {dtype} | {desc} |")

    # Always add 'parameters' keyword
    svc_badge = param_badge(SERVICE_BADGE_YES)
    uber_badge = param_badge(UBER_BADGE_YES)
    lines.append(
        f"| __parameters__ | {svc_badge} | {uber_badge}"
        f" | query | _dictionary_ | Full query string parameters payload in JSON format. |"
    )

    # For POST/PATCH/PUT, add body keyword
    if http_method in ("POST", "PATCH", "PUT") and body_params:
        svc_badge = param_badge(SERVICE_BADGE_YES)
        uber_badge = param_badge(UBER_BADGE_REQUIRED)
        lines.append(
            f"| __body__ | {svc_badge} | {uber_badge}"
            f" | body | _dictionary_ | Full body payload as a JSON formatted dictionary. |"
        )

    return "\n".join(lines)


def _build_example_args(params: list[dict], http_method: str, style: str) -> str:
    """Build the argument string for code examples.

    style: 'pep8', 'opid', or 'uber'
    """
    query_path, body_params = _classify_params(params)

    args = []
    for p in query_path:
        args.append(f'{p["name"]}={_param_example_value(p)}')

    if style == "uber" and http_method in ("POST", "PATCH", "PUT") and body_params:
        # Uber uses body={...} with camelCase
        body_fields = []
        for p in body_params:
            body_fields.append(f'    "{p["name"]}": {_param_example_value(p)}')
        body_str = "body={\n" + ",\n".join(body_fields) + "\n}"
        args.append(body_str)
    elif style in ("pep8", "opid") and body_params:
        # Service class uses flat snake_case kwargs
        for p in body_params:
            args.append(f'{p["name"]}={_param_example_value(p)}')

    return args


def _format_call(prefix: str, args: list[str], indent: int) -> str:
    """Format a function call with proper continuation indent."""
    if not args:
        return f"{prefix})"

    pad = " " * indent
    formatted = [prefix + args[0]]
    for arg in args[1:]:
        if arg.startswith("body={"):
            # Multi-line body dict — indent each line
            body_lines = arg.split("\n")
            formatted.append(pad + body_lines[0])
            for bl in body_lines[1:]:
                formatted.append(pad + bl)
        else:
            formatted.append(pad + arg)

    # Close paren on last line or new line
    last = formatted[-1]
    if last.rstrip().endswith("}"):
        formatted.append(pad + ")")
    else:
        formatted[-1] = last
        formatted.append(pad + ")")
    return ",\n".join(formatted[:len(args)]) + "\n" + formatted[-1] if len(args) > 0 else formatted[0]


def generate_code_examples(
    class_name: str, op_id: str, pep8_name: str,
    params: list[dict], http_method: str,
) -> str:
    """Generate the three code example blocks for an operation."""
    lines = []

    # Common instantiation padding
    class_pad = " " * len(f"falcon = {class_name}(")
    uber_pad = " " * len("falcon = APIHarnessV2(")

    # Build args
    pep8_args = _build_example_args(params, http_method, "pep8")
    opid_args = _build_example_args(params, http_method, "opid")
    uber_args = _build_example_args(params, http_method, "uber")

    # PEP8 example
    pep8_call_prefix = f"response = falcon.{pep8_name}("
    pep8_pad = " " * len(pep8_call_prefix)

    lines.append("#### Usage")
    lines.append("")
    lines.append("##### Service class example (PEP8 syntax)")
    lines.append("")
    lines.append("```python")
    lines.append(f"from falconpy import {class_name}")
    lines.append("")
    lines.append("# Do not hardcode API credentials!")
    lines.append(f"falcon = {class_name}(client_id=CLIENT_ID,")
    lines.append(f"{class_pad}client_secret=CLIENT_SECRET")
    lines.append(f"{class_pad})")
    lines.append("")
    if pep8_args:
        lines.append(f"{pep8_call_prefix}{pep8_args[0]},")
        for arg in pep8_args[1:]:
            lines.append(f"{pep8_pad}{arg},")
        lines[-1] = lines[-1].rstrip(",")  # Remove trailing comma from last arg
        lines.append(f"{pep8_pad})")
    else:
        lines.append(f"{pep8_call_prefix})")
    lines.append("print(response)")
    lines.append("```")

    # Operation ID example
    opid_call_prefix = f"response = falcon.{op_id}("
    opid_pad = " " * len(opid_call_prefix)

    lines.append("")
    lines.append("##### Service class example (Operation ID syntax)")
    lines.append("")
    lines.append("```python")
    lines.append(f"from falconpy import {class_name}")
    lines.append("")
    lines.append("# Do not hardcode API credentials!")
    lines.append(f"falcon = {class_name}(client_id=CLIENT_ID,")
    lines.append(f"{class_pad}client_secret=CLIENT_SECRET")
    lines.append(f"{class_pad})")
    lines.append("")
    if opid_args:
        lines.append(f"{opid_call_prefix}{opid_args[0]},")
        for arg in opid_args[1:]:
            lines.append(f"{opid_pad}{arg},")
        lines[-1] = lines[-1].rstrip(",")
        lines.append(f"{opid_pad})")
    else:
        lines.append(f"{opid_call_prefix})")
    lines.append("print(response)")
    lines.append("```")

    # Uber class example
    uber_cmd_prefix = 'response = falcon.command('
    uber_call_prefix = f'{uber_cmd_prefix}"{op_id}",'
    uber_call_pad = " " * len(uber_cmd_prefix)

    lines.append("")
    lines.append("##### Uber class example")
    lines.append("")
    lines.append("```python")
    lines.append("from falconpy import APIHarnessV2")
    lines.append("")
    lines.append("# Do not hardcode API credentials!")
    lines.append("falcon = APIHarnessV2(client_id=CLIENT_ID,")
    lines.append(f"{uber_pad}client_secret=CLIENT_SECRET")
    lines.append(f"{uber_pad})")
    lines.append("")
    if uber_args:
        lines.append(f"{uber_call_prefix}")
        for arg in uber_args:
            if arg.startswith("body={"):
                # Handle multi-line body
                body_lines = arg.split("\n")
                lines.append(f"{uber_call_pad}{body_lines[0]}")
                for bl in body_lines[1:]:
                    lines.append(f"{uber_call_pad}{bl}")
            else:
                lines.append(f"{uber_call_pad}{arg},")
        lines[-1] = lines[-1].rstrip(",")
        lines.append(f"{uber_call_pad})")
    else:
        lines.append(f'response = falcon.command("{op_id}")')
    lines.append("print(response)")
    lines.append("```")

    return "\n".join(lines)


def generate_operation_section(
    op: dict, class_name: str, aliases: dict,
    scopes: list[str],
) -> str:
    """Generate a complete ### section for one operation."""
    op_id = op["operation_id"]
    http_method = op["http_method"]
    route = op["route"]
    description = op["description"]
    params = op.get("params", [])
    pep8_name = aliases.get(op_id, op_id)
    if pep8_name is None:
        pep8_name = op_id

    lines = []
    lines.append(f"### {op_id}")
    lines.append(description)
    lines.append("")
    lines.append("#### PEP8 method name")
    lines.append(f"*{pep8_name}*")
    lines.append("")

    # Endpoint table
    method_badge = HTTP_METHOD_BADGES.get(http_method, f"![{http_method}](https://img.shields.io/badge/-{http_method}-gray)")
    lines.append("#### Endpoint")
    lines.append("| Method | Route |")
    lines.append("| :-: | :-- |")
    lines.append(f"| {method_badge} | `{route}`|")
    lines.append("")

    # Required Scope
    lines.append("#### Required Scope")
    if scopes:
        for s in scopes:
            lines.append(scope_badge(s))
    else:
        lines.append("_No scope requirements defined._")
    lines.append("")

    # Content-Type
    lines.append("#### Content-Type")
    lines.append("- Produces: _application/json_")
    lines.append("")

    # Parameter table
    lines.append(generate_param_table(params, http_method))
    lines.append("")

    # Code examples
    lines.append(generate_code_examples(class_name, op_id, pep8_name, params, http_method))
    lines.append("")

    # Back to TOC
    lines.append("> Back to [Table of Contents](#table-of-contents)")

    return "\n".join(lines)


def generate_full_page(
    module_data: dict, scopes_map: dict, version: str = "latest",
) -> str:
    """Generate a complete wiki page for a NEW service collection.

    Only use for brand-new services that have no existing wiki page.
    For existing pages, use update_existing_page() instead.

    Args:
        module_data: A single module's data from parse_all_sources()
        scopes_map: {operation_id: [scope_strings]} from scope extractor
        version: Version string for the page updated badge
    """
    class_name = module_data["class_name"] or module_data["service_name"].title()
    aliases = module_data.get("aliases", {})

    # Order operations as they appear in the endpoint file
    operations = list(module_data["operations"].values())

    parts = []
    parts.append(generate_page_header(class_name, version))
    parts.append(generate_toc(operations, aliases))
    parts.append("")
    parts.append(CREDENTIAL_WARNING)
    parts.append("")
    parts.append("")

    for op in operations:
        op_scopes = _resolve_scopes(op["operation_id"], scopes_map, aliases, op)
        parts.append(generate_operation_section(op, class_name, aliases, op_scopes))
        parts.append("")

    return "\n".join(parts)


def update_existing_page(
    existing_content: str,
    module_data: dict,
    scopes_map: dict,
    added_ops: list[str],
    removed_ops: list[str],
) -> str:
    """Surgically insert/remove operations in an existing wiki page.

    Preserves everything else: header, samples badge, manual ordering,
    custom descriptions, etc.

    Args:
        existing_content: The current wiki page markdown
        module_data: Source data for this module
        scopes_map: {operation_id: [scope_strings]}
        added_ops: Operation IDs to insert
        removed_ops: Operation IDs to remove from the page
    """
    import re

    lines = existing_content.splitlines()
    class_name = module_data["class_name"] or module_data["service_name"].title()
    aliases = module_data.get("aliases", {})

    # --- Remove operations ---
    for op_id in removed_ops:
        # Remove TOC row: find the line containing the op_id link
        anchor = op_id.lower()
        toc_pattern = f"__[{op_id}](#{anchor})__"
        lines = [l for l in lines if toc_pattern not in l]

        # Remove body section: ### OpId through next ### or end of file
        content = "\n".join(lines)
        section_re = re.compile(
            rf"^### {re.escape(op_id)}\n.*?(?=^### |\Z)",
            re.MULTILINE | re.DOTALL,
        )
        content = section_re.sub("", content)
        # Also remove any trailing "Back to TOC" that belonged to this section
        lines = content.splitlines()

    # --- Insert operations ---
    for op_id in added_ops:
        op = module_data["operations"].get(op_id)
        if not op:
            continue

        pep8_name = aliases.get(op_id, op_id)
        if pep8_name is None:
            pep8_name = op_id

        # Generate TOC row
        toc_row = generate_toc_entry(op_id, pep8_name, op["description"])

        # Insert TOC row: find last TOC row (starts with "| <table>") and add after it
        last_toc_idx = None
        for i, line in enumerate(lines):
            if line.startswith("| <table>"):
                last_toc_idx = i
        if last_toc_idx is not None:
            lines.insert(last_toc_idx + 1, toc_row)

        # Generate operation section
        op_scopes = _resolve_scopes(op_id, scopes_map, aliases, op)
        section = generate_operation_section(op, class_name, aliases, op_scopes)

        # Insert section: add before the last line of the file (or at end)
        # Find the last "Back to [Table of Contents]" line and insert after it
        last_back_idx = None
        for i, line in enumerate(lines):
            if "> Back to [Table of Contents]" in line:
                last_back_idx = i
        if last_back_idx is not None:
            lines.insert(last_back_idx + 1, "")
            lines.insert(last_back_idx + 2, section)
            lines.insert(last_back_idx + 3, "")
        else:
            # No "Back to TOC" found, append to end
            lines.append("")
            lines.append(section)
            lines.append("")

    # Clean up any double blank lines left by removals
    result = "\n".join(lines)
    while "\n\n\n\n" in result:
        result = result.replace("\n\n\n\n", "\n\n\n")

    return result
