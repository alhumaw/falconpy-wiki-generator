"""Parse FalconPy endpoint and service class files to extract operation data."""
import ast
import re
from pathlib import Path


def parse_endpoint_file(filepath: str) -> list[dict]:
    """Parse a _endpoint/_*.py file and return a list of operation dicts.

    Each entry in the endpoint list has the structure:
    [operation_id, http_method, route, description, service_name, [params]]
    """
    content = Path(filepath).read_text()
    match = re.search(r'(_\w+_endpoints)\s*=\s*(\[.*\])', content, re.DOTALL)
    if not match:
        return []
    raw_list = ast.literal_eval(match.group(2))
    return [
        {
            "operation_id": entry[0],
            "http_method": entry[1],
            "route": entry[2],
            "description": entry[3],
            "service_name": entry[4],
            "params": entry[5] if len(entry) > 5 else [],
        }
        for entry in raw_list
    ]


def parse_service_class(filepath: str) -> dict:
    """Parse a service class .py file to extract class name and alias table.

    The alias table at the bottom of each service class maps
    OperationId = pep8_method_name for backwards compatibility.
    """
    content = Path(filepath).read_text()
    tree = ast.parse(content)

    class_name = None
    aliases = {}

    for node in ast.walk(tree):
        # Find the class inheriting from ServiceClass
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                base_name = None
                if isinstance(base, ast.Name):
                    base_name = base.id
                elif isinstance(base, ast.Attribute):
                    base_name = base.attr
                if base_name == "ServiceClass":
                    class_name = node.name
                    # Extract alias assignments (OperationId = method_name)
                    for item in node.body:
                        if isinstance(item, ast.Assign) and len(item.targets) == 1:
                            target = item.targets[0]
                            if isinstance(target, ast.Name) and isinstance(item.value, ast.Name):
                                aliases[target.id] = item.value.id
                    break

    # Also extract operation_id from process_service_request calls
    # to catch methods that don't have explicit alias lines
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func_name = None
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                func_name = node.func.attr
            if func_name == "process_service_request":
                for kw in node.keywords:
                    if kw.arg == "operation_id" and isinstance(kw.value, ast.Constant):
                        op_id = kw.value.value
                        if op_id not in aliases:
                            aliases[op_id] = None  # No PEP8 alias known

    return {
        "class_name": class_name,
        "aliases": aliases,
    }


def parse_all_sources(source_dir: str) -> dict[str, dict]:
    """Parse all endpoint and service class files.

    Returns dict keyed by module name (e.g., 'hosts'):
    {
        "hosts": {
            "operations": {"CombinedHiddenDevicesByFilter": {...}, ...},
            "class_name": "Hosts",
            "service_name": "hosts",
            "aliases": {"CombinedHiddenDevicesByFilter": "query_hidden_devices_combined", ...},
        },
        ...
    }
    """
    source_path = Path(source_dir)
    endpoint_dir = source_path / "_endpoint"
    if not endpoint_dir.is_dir():
        return {}

    result = {}

    for ep_file in sorted(endpoint_dir.glob("_*.py")):
        if ep_file.name == "__init__.py":
            continue

        # _hosts.py -> hosts
        module_name = ep_file.stem.lstrip("_")
        operations_list = parse_endpoint_file(str(ep_file))

        if not operations_list:
            continue

        # Build operations dict keyed by operation_id
        operations = {}
        service_name = None
        for op in operations_list:
            operations[op["operation_id"]] = op
            if service_name is None:
                service_name = op["service_name"]

        # Try to find the corresponding service class file
        service_file = source_path / f"{module_name}.py"
        class_name = None
        aliases = {}
        if service_file.exists():
            sc_data = parse_service_class(str(service_file))
            class_name = sc_data["class_name"]
            aliases = sc_data["aliases"]

        result[module_name] = {
            "operations": operations,
            "class_name": class_name,
            "service_name": service_name or module_name,
            "aliases": aliases,
        }

    return result
