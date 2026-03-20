"""Update auxiliary wiki pages (_Sidebar.md, All-Operations.md, Operations-by-Collection.md)."""
import re
from pathlib import Path

from .diff_engine import module_to_wiki_filename


def _display_name(module_name: str) -> str:
    """Convert module name to display name: hosts -> Hosts, cloud_aws_registration -> Cloud Aws Registration."""
    return " ".join(w.capitalize() for w in module_name.split("_"))


def update_sidebar(sidebar_path: str, diff: dict, source: dict) -> str | None:
    """Add/remove service collection entries in _Sidebar.md.

    Returns updated content, or None if no changes needed.
    """
    path = Path(sidebar_path)
    if not path.exists():
        return None

    content = path.read_text()
    lines = content.splitlines()
    changed = False

    # Find the __Service Collections__ section
    sc_start = None
    sc_end = None
    for i, line in enumerate(lines):
        if "__Service Collections__" in line:
            sc_start = i + 1
        elif sc_start is not None and line.startswith("*") and not line.startswith("    "):
            sc_end = i
            break
    if sc_start is None:
        return None
    if sc_end is None:
        sc_end = len(lines)

    # Collect new services to add
    new_entries = []
    for module_name, changes in diff.items():
        if changes["is_new_service"]:
            wiki_fn = changes["wiki_filename"]
            display = _display_name(module_name)
            new_entries.append(f"    + [{display}]({wiki_fn})")
            changed = True

    if not changed:
        return None

    # Insert new entries in alphabetical order
    sc_lines = lines[sc_start:sc_end]
    sc_lines.extend(new_entries)
    # Sort the service collection lines alphabetically by display name
    sc_lines.sort(key=lambda l: l.strip().lower())

    result = lines[:sc_start] + sc_lines + lines[sc_end:]
    return "\n".join(result) + "\n"


def _update_badge_count(lines: list[str], badge_prefix: str, new_count: int) -> list[str]:
    """Update a shields.io badge count in-place. e.g. operations-1364 -> operations-1337."""
    pattern = re.compile(rf"(!\[.*?\]\(https://img\.shields\.io/badge/{badge_prefix}-)\d+(-)")
    for i, line in enumerate(lines):
        if pattern.search(line):
            lines[i] = pattern.sub(rf"\g<1>{new_count}\2", line)
            break
    return lines


def fix_badge_counts(filepath: str, source: dict) -> str | None:
    """Fix operation/collection badge counts and re-sort All-Operations table.

    Returns updated content, or None if nothing changed.
    """
    path = Path(filepath)
    if not path.exists():
        return None

    content = path.read_text()
    lines = content.splitlines()

    total_ops = sum(len(m["operations"]) for m in source.values())
    total_collections = len(source)

    changed = False

    # Fix badge counts
    ops_match = re.search(r"badge/operations-(\d+)-", content)
    coll_match = re.search(r"badge/collections-(\d+)-", content)
    current_ops = int(ops_match.group(1)) if ops_match else -1
    current_coll = int(coll_match.group(1)) if coll_match else -1

    if current_ops != total_ops or current_coll != total_collections:
        lines = _update_badge_count(lines, "operations", total_ops)
        lines = _update_badge_count(lines, "collections", total_collections)
        changed = True

    # Re-sort the main table if present (All-Operations.md)
    table_start = None
    for i, line in enumerate(lines):
        if line.startswith("| Operation ID |"):
            table_start = i + 2
            break

    if table_start is not None:
        table_rows = []
        table_end = table_start
        for i in range(table_start, len(lines)):
            if lines[i].startswith("|"):
                table_rows.append(lines[i])
                table_end = i + 1
            else:
                break

        def sort_key(row):
            m = re.search(r"title=['\"]([^'\"]+)['\"]", row)
            return m.group(1).lower() if m else ""

        sorted_rows = sorted(table_rows, key=sort_key)
        if sorted_rows != table_rows:
            lines = lines[:table_start] + sorted_rows + lines[table_end:]
            changed = True

    if not changed:
        return None

    return "\n".join(lines) + "\n"


def update_all_operations(filepath: str, diff: dict, source: dict) -> str | None:
    """Add/remove operation entries in All-Operations.md (alphabetically sorted).

    Returns updated content, or None if no changes needed.
    """
    path = Path(filepath)
    if not path.exists():
        return None

    content = path.read_text()
    lines = content.splitlines()
    changed = False

    # Find the table start (header row)
    table_start = None
    for i, line in enumerate(lines):
        if line.startswith("| Operation ID |"):
            table_start = i + 2  # Skip header + separator
            break
    if table_start is None:
        return None

    # Extract existing table rows
    table_rows = []
    table_end = table_start
    for i in range(table_start, len(lines)):
        if lines[i].startswith("|"):
            table_rows.append(lines[i])
            table_end = i + 1
        else:
            break

    # Remove operations (match either quote style)
    for module_name, changes in diff.items():
        for op_id in changes.get("removed", []):
            before = len(table_rows)
            table_rows = [r for r in table_rows if f"title='{op_id}'" not in r and f'title="{op_id}"' not in r]
            if len(table_rows) < before:
                changed = True

    # Add new operations
    for module_name, changes in diff.items():
        wiki_fn = changes["wiki_filename"]
        display = _display_name(module_name)
        for op_id in changes.get("added", []):
            anchor = op_id.lower()
            desc = source[module_name]["operations"][op_id].get("description", "")
            row = (
                f"| <a href='{wiki_fn}#{anchor}' title='{op_id}'>{op_id}</a>"
                f" | [{display}]({wiki_fn}) | {desc} |"
            )
            table_rows.append(row)
            changed = True

    if not changed:
        return None

    # Sort alphabetically by operation ID (case-insensitive, either quote style)
    def sort_key(row):
        m = re.search(r"title=['\"]([^'\"]+)['\"]", row)
        return m.group(1).lower() if m else ""
    table_rows.sort(key=sort_key)

    result = lines[:table_start] + table_rows + lines[table_end:]

    return "\n".join(result) + "\n"


def update_operations_by_collection(filepath: str, diff: dict, source: dict) -> str | None:
    """Add/remove operation entries grouped by service collection.

    Returns updated content, or None if no changes needed.
    """
    path = Path(filepath)
    if not path.exists():
        return None

    content = path.read_text()
    lines = content.splitlines()
    changed = False

    for module_name, changes in diff.items():
        wiki_fn = changes["wiki_filename"]

        # Remove operations from existing section (match either quote style)
        for op_id in changes.get("removed", []):
            before = len(lines)
            lines = [l for l in lines if f"title='{op_id}'" not in l and f'title="{op_id}"' not in l]
            if len(lines) < before:
                changed = True

        # For new services, add a new section
        if changes["is_new_service"] and changes.get("added"):
            display = _display_name(module_name)
            new_section = [
                "",
                f"## {display}",
                "| Operation ID | Description |",
                "| :--- | :--- |",
            ]
            for op_id in changes["added"]:
                anchor = op_id.lower()
                desc = source[module_name]["operations"][op_id].get("description", "")
                new_section.append(
                    f"| <a href='{wiki_fn}#{anchor}' title='{op_id}'>{op_id}</a> | {desc} |"
                )
            lines.extend(new_section)
            changed = True
        elif not changes["is_new_service"] and changes.get("added"):
            # Find the existing section for this collection and add ops
            section_header = _display_name(module_name)
            section_idx = None
            section_end = None
            for i, line in enumerate(lines):
                if line.strip() == f"## {section_header}":
                    section_idx = i
                elif section_idx is not None and line.startswith("## ") and i > section_idx:
                    section_end = i
                    break

            if section_idx is not None:
                if section_end is None:
                    section_end = len(lines)
                # Find the last table row in this section
                last_table_row = None
                for i in range(section_idx + 1, section_end):
                    if lines[i].startswith("|"):
                        last_table_row = i
                # Insert new rows after the last table row
                new_rows = []
                for op_id in changes["added"]:
                    anchor = op_id.lower()
                    desc = source[module_name]["operations"][op_id].get("description", "")
                    new_rows.append(
                        f"| <a href='{wiki_fn}#{anchor}' title='{op_id}'>{op_id}</a> | {desc} |"
                    )
                insert_at = (last_table_row + 1) if last_table_row is not None else section_end
                lines = lines[:insert_at] + new_rows + lines[insert_at:]
                changed = True

    if not changed:
        return None

    # Count total operations and collections from the page content
    total_ops = sum(1 for l in lines if "title=" in l and "<a href=" in l)
    total_collections = sum(1 for l in lines if l.startswith("## ") and l.strip() != "## Table of Contents")
    lines = _update_badge_count(lines, "operations", total_ops)
    lines = _update_badge_count(lines, "collections", total_collections)

    return "\n".join(lines) + "\n"
