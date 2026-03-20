"""Compare source vs wiki operations to find additions/deletions per service."""
from pathlib import Path

from .wiki_mapping import MODULE_TO_WIKI, IGNORED_MODULES


def module_to_wiki_filename(module_name: str) -> str:
    """Convert source module name to wiki filename stem.

    First checks the explicit MODULE_TO_WIKI mapping, then falls back to
    naive conversion: hosts -> Hosts, cloud_aws_registration -> Cloud-Aws-Registration.
    """
    if module_name in MODULE_TO_WIKI:
        return MODULE_TO_WIKI[module_name]
    return "-".join(w.capitalize() for w in module_name.split("_"))


def compute_diff(source: dict, wiki: dict, wiki_dir: str = None) -> dict:
    """Find operation additions/deletions per service.

    Compares endpoint-defined operation IDs AND backwards-compatibility aliases
    from the source against the wiki's ### headings. An operation is only
    reported as "added" if neither its endpoint ID nor any alias appears in
    the wiki; "removed" if the wiki heading doesn't match any known source name.

    Args:
        source: Output of parse_all_sources() — {module_name: {operations, ...}}
        wiki: Output of parse_all_wiki_pages() — {wiki_filename: {operation_ids, ...}}
        wiki_dir: Path to wiki Service-Collections dir for case-insensitive filename matching

    Returns dict keyed by module_name with entries only for services that changed.
    """
    # Build case-insensitive map of actual wiki filenames
    actual_wiki_files = {}
    if wiki_dir:
        for f in Path(wiki_dir).glob("*.md"):
            actual_wiki_files[f.stem.lower()] = f.stem

    diff = {}
    for module_name, src in source.items():
        if module_name in IGNORED_MODULES:
            continue
        derived = module_to_wiki_filename(module_name)
        # Use actual wiki filename if it exists (handles casing quirks)
        wiki_key = actual_wiki_files.get(derived.lower(), derived)

        # All names the source knows about: endpoint IDs + alias keys + alias values
        source_ops = set(src["operations"].keys())
        aliases = src.get("aliases", {})
        all_source_names = set(source_ops)
        all_source_names.update(aliases.keys())
        for v in aliases.values():
            if v is not None:
                all_source_names.add(v)

        wiki_ops = set(wiki[wiki_key]["operation_ids"]) if wiki_key in wiki else set()

        # "added" = endpoint ops that aren't in the wiki AND none of their
        # aliases are in the wiki either
        added = []
        seen_pep8 = set()  # Deduplicate: only one op per PEP8 method
        for op_id in sorted(source_ops):
            if op_id in wiki_ops:
                continue
            # Check if any alias for this op is in the wiki
            alias_names = {op_id}
            pep8 = aliases.get(op_id)
            if pep8:
                alias_names.add(pep8)
            # Also check reverse: aliases that point to the same method
            if pep8:
                for k, v in aliases.items():
                    if v == pep8:
                        alias_names.add(k)
            if not alias_names & wiki_ops:
                # Skip if we already have an op for this PEP8 method
                if pep8 and pep8 in seen_pep8:
                    continue
                added.append(op_id)
                if pep8:
                    seen_pep8.add(pep8)

        # "removed" = wiki ops that aren't in any source name
        removed = sorted(wiki_ops - all_source_names)

        if added or removed:
            diff[module_name] = {
                "added": added,
                "removed": removed,
                "is_new_service": wiki_key not in wiki,
                "wiki_filename": wiki_key,
            }
    return diff
