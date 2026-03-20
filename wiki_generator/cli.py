"""CLI entry point for the FalconPy Wiki Generator."""
import argparse
import json
import shutil
import sys
from pathlib import Path

from .source_parser import parse_all_sources
from .wiki_parser import parse_all_wiki_pages
from .diff_engine import compute_diff
from .scope_extractor import get_all_operation_scopes
from .page_generator import generate_full_page, update_existing_page
from .auxiliary_updater import (
    update_sidebar,
    update_all_operations,
    update_operations_by_collection,
    fix_badge_counts,
)


def main():
    parser = argparse.ArgumentParser(description="FalconPy Wiki Generator")
    parser.add_argument("--source-dir", required=True,
                        help="Path to falconpy/src/falconpy/")
    parser.add_argument("--wiki-dir", required=True,
                        help="Path to falconpy.wiki/")
    parser.add_argument("--spec", required=True,
                        help="Path to CrowdStrike Swagger spec file")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would change without writing files")
    parser.add_argument("--version", default=None,
                        help="Version string for Page Updated badge")
    args = parser.parse_args()

    # Check for oastools
    if not shutil.which("oastools"):
        print("Error: oastools not found on PATH.", file=sys.stderr)
        print("Install from: https://github.com/CrowdStrike/oastools", file=sys.stderr)
        sys.exit(1)

    # Extract all scopes from spec in a single pass via oastools
    print("Extracting scopes from spec via oastools...")
    scopes = get_all_operation_scopes(args.spec)
    print(f"  Found scopes for {len(scopes)} operations.")

    # Load version
    version = args.version
    if not version:
        version = "latest"

    # Parse source and wiki
    print("Parsing source code...")
    source = parse_all_sources(args.source_dir)
    source_op_count = sum(len(m["operations"]) for m in source.values())
    print(f"  Found {len(source)} service modules, {source_op_count} total operations.")

    wiki_sc_dir = str(Path(args.wiki_dir) / "Service-Collections")
    print("Parsing wiki pages...")
    wiki = parse_all_wiki_pages(wiki_sc_dir)
    wiki_op_count = sum(len(w["operation_ids"]) for w in wiki.values())
    print(f"  Found {len(wiki)} wiki pages, {wiki_op_count} total operations.")

    # Diff
    diff = compute_diff(source, wiki, wiki_dir=wiki_sc_dir)

    # Auxiliary page paths
    sidebar_path = str(Path(args.wiki_dir) / "_Sidebar.md")
    all_ops_path = str(Path(args.wiki_dir) / "Operations" / "All-Operations.md")
    ops_by_coll_path = str(Path(args.wiki_dir) / "Operations" / "Operations-by-Collection.md")

    if not diff:
        print("\nNo operation changes detected.")
    else:
        # Report
        print(f"\nChanges detected in {len(diff)} service(s):\n")
        for module, changes in sorted(diff.items()):
            label = "NEW SERVICE" if changes["is_new_service"] else "MODIFIED"
            print(f"  [{label}] {changes['wiki_filename']}")
            for op in changes["added"]:
                print(f"    + {op}")
            for op in changes["removed"]:
                print(f"    - {op}")
        print()

        if not args.dry_run:
            # Generate / update affected pages
            sc_path = Path(wiki_sc_dir)
            sc_path.mkdir(parents=True, exist_ok=True)

            for module, changes in diff.items():
                out_path = sc_path / f"{changes['wiki_filename']}.md"

                if changes["is_new_service"]:
                    page_content = generate_full_page(
                        module_data=source[module],
                        scopes_map=scopes,
                        version=version,
                    )
                    out_path.write_text(page_content)
                    print(f"  Created {out_path}")
                else:
                    existing_content = out_path.read_text()
                    page_content = update_existing_page(
                        existing_content=existing_content,
                        module_data=source[module],
                        scopes_map=scopes,
                        added_ops=changes["added"],
                        removed_ops=changes["removed"],
                    )
                    out_path.write_text(page_content)
                    print(f"  Updated {out_path}")

            # Update auxiliary pages
            if (content := update_sidebar(sidebar_path, diff, source)):
                Path(sidebar_path).write_text(content)
                print("  Updated _Sidebar.md")

            if Path(all_ops_path).exists():
                if (content := update_all_operations(all_ops_path, diff, source)):
                    Path(all_ops_path).write_text(content)
                    print("  Updated All-Operations.md")

            if Path(ops_by_coll_path).exists():
                if (content := update_operations_by_collection(ops_by_coll_path, diff, source)):
                    Path(ops_by_coll_path).write_text(content)
                    print("  Updated Operations-by-Collection.md")

    # Always fix badge counts (even with no diff or dry-run)
    if not args.dry_run:
        for ops_path, label in [
            (all_ops_path, "All-Operations.md"),
            (ops_by_coll_path, "Operations-by-Collection.md"),
        ]:
            if (content := fix_badge_counts(ops_path, source)):
                Path(ops_path).write_text(content)
                print(f"  Fixed badge counts in {label}")

    print("\nDone.")


if __name__ == "__main__":
    main()
