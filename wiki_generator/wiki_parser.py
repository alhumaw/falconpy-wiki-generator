"""Parse existing wiki Service-Collections/*.md files to extract documented operations."""
import re
from pathlib import Path


def parse_wiki_page(filepath: str) -> dict:
    """Extract operation IDs from ### headings in a wiki .md file."""
    content = Path(filepath).read_text()
    operation_ids = re.findall(r'^### (\S+)', content, re.MULTILINE)
    return {
        "wiki_filename": Path(filepath).stem,
        "operation_ids": operation_ids,
    }


def parse_all_wiki_pages(wiki_dir: str) -> dict[str, dict]:
    """Parse all Service-Collections/*.md files.

    Returns dict keyed by wiki filename stem (e.g., 'Hosts'):
    {
        "Hosts": {"wiki_filename": "Hosts", "operation_ids": ["Op1", "Op2", ...]},
        ...
    }
    """
    wiki_path = Path(wiki_dir)
    if not wiki_path.is_dir():
        return {}
    return {
        r["wiki_filename"]: r
        for md in sorted(wiki_path.glob("*.md"))
        if (r := parse_wiki_page(str(md)))
    }
