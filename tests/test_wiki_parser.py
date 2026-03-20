"""Tests for wiki_parser module."""
from wiki_generator.wiki_parser import parse_wiki_page, parse_all_wiki_pages


def test_parse_wiki_page(tmp_path):
    md = tmp_path / "Hosts.md"
    md.write_text("""\
# Using the Hosts service collection

Some intro text.

### GetDeviceDetails
Details about this operation.

### QueryDevicesByFilter
Another operation.

### PerformActionV2
Yet another.
""")
    result = parse_wiki_page(str(md))
    assert result["wiki_filename"] == "Hosts"
    assert result["operation_ids"] == ["GetDeviceDetails", "QueryDevicesByFilter", "PerformActionV2"]


def test_parse_wiki_page_no_operations(tmp_path):
    md = tmp_path / "Empty.md"
    md.write_text("# Just a heading\nSome text.\n")
    result = parse_wiki_page(str(md))
    assert result["wiki_filename"] == "Empty"
    assert result["operation_ids"] == []


def test_parse_all_wiki_pages(tmp_path):
    (tmp_path / "Hosts.md").write_text("### GetDeviceDetails\n### QueryDevices\n")
    (tmp_path / "Alerts.md").write_text("### GetAlertsV1\n")
    result = parse_all_wiki_pages(str(tmp_path))
    assert "Hosts" in result
    assert result["Hosts"]["operation_ids"] == ["GetDeviceDetails", "QueryDevices"]
    assert "Alerts" in result
    assert result["Alerts"]["operation_ids"] == ["GetAlertsV1"]


def test_parse_all_wiki_pages_missing_dir(tmp_path):
    result = parse_all_wiki_pages(str(tmp_path / "nonexistent"))
    assert result == {}
