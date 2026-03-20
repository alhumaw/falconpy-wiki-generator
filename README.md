# FalconPy Wiki Generator

Automatically detects additions and deletions of API operations in the [FalconPy](https://github.com/CrowdStrike/falconpy) source code and surgically updates the corresponding wiki pages.

## Requirements

- Python 3.12+
- [oastools](https://github.com/CrowdStrike/oastools) on `PATH`

## Usage

```bash
python3 -m wiki_generator \
  --source-dir falconpy/src/falconpy \
  --wiki-dir falconpy.wiki \
  --spec spec \
  --dry-run
```

| Flag | Required | Description |
| :--- | :--- | :--- |
| `--source-dir` | Yes | Path to `falconpy/src/falconpy/` |
| `--wiki-dir` | Yes | Path to `falconpy.wiki/` |
| `--spec` | Yes | Path to the CrowdStrike Swagger spec JSON |
| `--dry-run` | No | Show what would change without writing files |
| `--version` | No | Version string for the "Page Updated" badge (default: `latest`) |

## What It Does

1. **Parses source code** - Reads `_endpoint/` files for operation definitions and service classes for PEP 8 aliases.
2. **Computes diff** - Compares source operations against wiki headings, accounting for backwards-compatibility aliases.
3. **Updates wiki pages** - Generates complete pages for new services; surgically inserts/removes operations on existing pages (preserves samples badges, ordering, custom descriptions).
4. **Updates auxiliary pages** - `_Sidebar.md`, `All-Operations.md`, `Operations-by-Collection.md`.
5. **Fixes badge counts** - Updates `operations-N` and `collections-N` shields to match source totals.

## Tests

```bash
python3 -m pytest tests/ -v
```
