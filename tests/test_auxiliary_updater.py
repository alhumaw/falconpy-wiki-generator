"""Tests for auxiliary_updater module."""
from wiki_generator.auxiliary_updater import (
    update_sidebar,
    update_all_operations,
    update_operations_by_collection,
)


def test_update_sidebar_new_service(tmp_path):
    sidebar = tmp_path / "_Sidebar.md"
    sidebar.write_text(
        "* __Service Collections__\n"
        "    + [Alerts](Alerts)\n"
        "    + [Hosts](Hosts)\n"
        "* __Other__\n"
    )
    diff = {
        "widgets": {
            "added": ["GetWidgets"],
            "removed": [],
            "is_new_service": True,
            "wiki_filename": "Widgets",
        }
    }
    source = {"widgets": {"operations": {"GetWidgets": {}}, "class_name": "Widgets"}}
    result = update_sidebar(str(sidebar), diff, source)
    assert result is not None
    assert "[Widgets](Widgets)" in result
    # Should be alphabetically ordered
    lines = result.splitlines()
    sc_lines = [l for l in lines if l.strip().startswith("+ [")]
    names = [l.strip() for l in sc_lines]
    assert names == sorted(names, key=str.lower)


def test_update_sidebar_no_new_service(tmp_path):
    sidebar = tmp_path / "_Sidebar.md"
    sidebar.write_text(
        "* __Service Collections__\n"
        "    + [Hosts](Hosts)\n"
    )
    diff = {
        "hosts": {
            "added": ["NewOp"],
            "removed": [],
            "is_new_service": False,
            "wiki_filename": "Hosts",
        }
    }
    source = {}
    result = update_sidebar(str(sidebar), diff, source)
    assert result is None  # No sidebar changes needed


def test_update_all_operations_add(tmp_path):
    ops_file = tmp_path / "All-Operations.md"
    ops_file.write_text(
        "# All Operations\n"
        "| Operation ID | Service Collection | Description |\n"
        "| :--- | :--- | :--- |\n"
        "| <a href='Hosts#getdevicedetails' title='GetDeviceDetails'>GetDeviceDetails</a> | [Hosts](Hosts) | Get details. |\n"
    )
    diff = {
        "hosts": {
            "added": ["NewOp"],
            "removed": [],
            "is_new_service": False,
            "wiki_filename": "Hosts",
        }
    }
    source = {
        "hosts": {
            "operations": {"NewOp": {"description": "A new operation."}},
            "class_name": "Hosts",
            "service_name": "hosts",
        }
    }
    result = update_all_operations(str(ops_file), diff, source)
    assert result is not None
    assert "NewOp" in result
    assert "A new operation." in result


def test_update_all_operations_remove(tmp_path):
    ops_file = tmp_path / "All-Operations.md"
    ops_file.write_text(
        "# All Operations\n"
        "| Operation ID | Service Collection | Description |\n"
        "| :--- | :--- | :--- |\n"
        "| <a href='Hosts#getdevicedetails' title='GetDeviceDetails'>GetDeviceDetails</a> | [Hosts](Hosts) | Get details. |\n"
        "| <a href='Hosts#oldop' title='OldOp'>OldOp</a> | [Hosts](Hosts) | Old operation. |\n"
    )
    diff = {
        "hosts": {
            "added": [],
            "removed": ["OldOp"],
            "is_new_service": False,
            "wiki_filename": "Hosts",
        }
    }
    source = {"hosts": {"operations": {}, "class_name": "Hosts"}}
    result = update_all_operations(str(ops_file), diff, source)
    assert result is not None
    assert "OldOp" not in result
    assert "GetDeviceDetails" in result


def test_update_operations_by_collection_new_service(tmp_path):
    ops_file = tmp_path / "Operations-by-Collection.md"
    ops_file.write_text(
        "# Operations by Collection\n"
        "## Hosts\n"
        "| Operation ID | Description |\n"
        "| :--- | :--- |\n"
        "| <a href='Hosts#getdevicedetails' title='GetDeviceDetails'>GetDeviceDetails</a> | Get details. |\n"
    )
    diff = {
        "widgets": {
            "added": ["GetWidgets"],
            "removed": [],
            "is_new_service": True,
            "wiki_filename": "Widgets",
        }
    }
    source = {
        "widgets": {
            "operations": {"GetWidgets": {"description": "Get widgets."}},
            "class_name": "Widgets",
        }
    }
    result = update_operations_by_collection(str(ops_file), diff, source)
    assert result is not None
    assert "## Widgets" in result
    assert "GetWidgets" in result
    assert "Get widgets." in result


def test_update_operations_by_collection_no_changes(tmp_path):
    ops_file = tmp_path / "Operations-by-Collection.md"
    ops_file.write_text("# Nothing\n")
    diff = {}
    source = {}
    result = update_operations_by_collection(str(ops_file), diff, source)
    assert result is None
