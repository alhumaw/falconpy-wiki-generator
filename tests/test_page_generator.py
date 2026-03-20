"""Tests for page_generator module."""
from wiki_generator.page_generator import (
    generate_page_header,
    generate_toc_entry,
    generate_toc,
    generate_param_table,
    generate_code_examples,
    generate_operation_section,
    generate_full_page,
    update_existing_page,
)


def test_generate_page_header():
    header = generate_page_header("Hosts", "1.6.1")
    assert "# Using the Hosts service collection" in header
    assert "cs-logo.png" in header
    assert "r%2Fcrowdstrike" in header
    assert "Uber%20class%20support" in header
    assert "Service%20class%20support" in header
    assert "1.6.1" in header


def test_generate_toc_entry():
    entry = generate_toc_entry("GetThings", "get_things", "Retrieve all things.")
    assert "__[GetThings](#getthings)__" in entry
    assert "[get_things](#getthings)" in entry
    assert "PEP 8" in entry
    assert "Retrieve all things." in entry


def test_generate_toc():
    ops = [
        {"operation_id": "GetThings", "http_method": "GET", "route": "/things/v1",
         "description": "Get things.", "service_name": "things", "params": []},
        {"operation_id": "CreateThing", "http_method": "POST", "route": "/things/v1",
         "description": "Create a thing.", "service_name": "things", "params": []},
    ]
    aliases = {"GetThings": "get_things", "CreateThing": "create_thing"}
    toc = generate_toc(ops, aliases)
    assert "## Table of Contents" in toc
    assert "[get_things](#getthings)" in toc
    assert "[create_thing](#creatething)" in toc


def test_generate_param_table_query_params():
    params = [
        {"name": "filter", "in": "query", "type": "string", "description": "A filter."},
        {"name": "limit", "in": "query", "type": "integer", "description": "Max records."},
    ]
    table = generate_param_table(params, "GET")
    assert "__filter__" in table
    assert "__limit__" in table
    assert "__parameters__" in table
    assert "_string_" in table
    assert "_integer_" in table
    # GET should not have body keyword row
    assert "__body__" not in table


def test_generate_param_table_body_params():
    params = [
        {"name": "ids", "in": "body", "type": "array", "description": "List of IDs."},
    ]
    table = generate_param_table(params, "POST")
    assert "__ids__" in table
    assert "__body__" in table
    # Body params get Uber=No (inactive)
    assert "No-inactive" in table
    # body keyword gets Uber=Required
    assert "Required-red" in table


def test_generate_code_examples_get():
    params = [
        {"name": "filter", "in": "query", "type": "string", "description": "Filter."},
    ]
    code = generate_code_examples("Hosts", "GetThings", "get_things", params, "GET")
    assert "from falconpy import Hosts" in code
    assert "falcon.get_things(" in code
    assert "falcon.GetThings(" in code
    assert 'falcon.command("GetThings"' in code
    assert "from falconpy import APIHarnessV2" in code
    assert "# Do not hardcode API credentials!" in code


def test_generate_code_examples_post_with_body():
    params = [
        {"name": "ids", "in": "body", "type": "array", "description": "IDs."},
    ]
    code = generate_code_examples("Hosts", "DoThing", "do_thing", params, "POST")
    # Uber should use body={}
    assert "body={" in code
    # Service class should use flat kwargs
    assert "falcon.do_thing(" in code


def test_generate_operation_section():
    op = {
        "operation_id": "GetThings",
        "http_method": "GET",
        "route": "/things/v1",
        "description": "Get all things.",
        "service_name": "things",
        "params": [{"name": "filter", "in": "query", "type": "string", "description": "Filter."}],
    }
    section = generate_operation_section(
        op, "Things", {"GetThings": "get_things"}, ["things:read"]
    )
    assert "### GetThings" in section
    assert "*get_things*" in section
    assert "GET" in section
    assert "`/things/v1`" in section
    assert "Things-READ-red" in section  # scope badge
    assert "Back to [Table of Contents]" in section


def test_generate_operation_section_no_scopes():
    op = {
        "operation_id": "GetThings",
        "http_method": "GET",
        "route": "/things/v1",
        "description": "Get all things.",
        "service_name": "things",
        "params": [],
    }
    section = generate_operation_section(op, "Things", {}, [])
    assert "No scope requirements defined" in section


def test_generate_full_page():
    module_data = {
        "operations": {
            "GetThings": {
                "operation_id": "GetThings",
                "http_method": "GET",
                "route": "/things/v1",
                "description": "Get all things.",
                "service_name": "things",
                "params": [{"name": "filter", "in": "query", "type": "string", "description": "Filter."}],
            },
        },
        "class_name": "Things",
        "service_name": "things",
        "aliases": {"GetThings": "get_things"},
    }
    scopes_map = {"GetThings": ["things:read"]}
    page = generate_full_page(module_data, scopes_map, version="1.0.0")

    # Header
    assert "# Using the Things service collection" in page
    # TOC
    assert "## Table of Contents" in page
    assert "[get_things](#getthings)" in page
    # Credential warning
    assert "client_id" in page
    assert "client_secret" in page
    # Operation section
    assert "### GetThings" in page
    assert "*get_things*" in page
    # Scope badge
    assert "Things-READ-red" in page
    # Code examples
    assert "from falconpy import Things" in page
    assert "from falconpy import APIHarnessV2" in page


EXISTING_PAGE = """\
![CrowdStrike Falcon](https://example.com/logo.png)
[![Samples Available](https://img.shields.io/badge/-Sample_Code-red)](https://example.com/samples)

# Using the Things service collection
![Uber class support](https://img.shields.io/badge/Uber%20class%20support-Yes-green)

## Table of Contents
| Operation ID | Description |
| :--- | :--- |
| <table><tr><td colspan='2'>__[GetThings](#getthings)__</td></tr><tr><td>PEP 8</td><td>[get_things](#getthings)</td></tr></table> | Get all things. |
| <table><tr><td colspan='2'>__[OldOp](#oldop)__</td></tr><tr><td>PEP 8</td><td>[old_op](#oldop)</td></tr></table> | Old operation. |

#### Passing credentials
> Some warning text.

### GetThings
Get all things.

#### PEP8 method name
*get_things*

#### Usage
```python
# example code
```

> Back to [Table of Contents](#table-of-contents)

### OldOp
Old operation to be removed.

#### PEP8 method name
*old_op*

#### Usage
```python
# old example code
```

> Back to [Table of Contents](#table-of-contents)
"""


def test_update_existing_page_insert():
    module_data = {
        "operations": {
            "GetThings": {
                "operation_id": "GetThings", "http_method": "GET",
                "route": "/things/v1", "description": "Get all things.",
                "service_name": "things", "params": [],
            },
            "NewOp": {
                "operation_id": "NewOp", "http_method": "POST",
                "route": "/things/v1", "description": "A new operation.",
                "service_name": "things", "params": [],
            },
        },
        "class_name": "Things",
        "service_name": "things",
        "aliases": {"GetThings": "get_things", "NewOp": "new_op"},
    }
    result = update_existing_page(
        EXISTING_PAGE, module_data, scopes_map={}, added_ops=["NewOp"], removed_ops=[],
    )
    # Samples badge is preserved
    assert "Sample_Code" in result
    # Original operation is preserved
    assert "### GetThings" in result
    assert "### OldOp" in result
    # New operation was inserted
    assert "### NewOp" in result
    assert "__[NewOp](#newop)__" in result
    # TOC row was added
    assert "[new_op](#newop)" in result


def test_update_existing_page_remove():
    module_data = {
        "operations": {
            "GetThings": {
                "operation_id": "GetThings", "http_method": "GET",
                "route": "/things/v1", "description": "Get all things.",
                "service_name": "things", "params": [],
            },
        },
        "class_name": "Things",
        "service_name": "things",
        "aliases": {"GetThings": "get_things"},
    }
    result = update_existing_page(
        EXISTING_PAGE, module_data, scopes_map={}, added_ops=[], removed_ops=["OldOp"],
    )
    # Samples badge preserved
    assert "Sample_Code" in result
    # Original operation preserved
    assert "### GetThings" in result
    # Removed operation is gone
    assert "### OldOp" not in result
    assert "__[OldOp](#oldop)__" not in result
    assert "Old operation to be removed" not in result


def test_update_existing_page_insert_and_remove():
    module_data = {
        "operations": {
            "GetThings": {
                "operation_id": "GetThings", "http_method": "GET",
                "route": "/things/v1", "description": "Get all things.",
                "service_name": "things", "params": [],
            },
            "NewOp": {
                "operation_id": "NewOp", "http_method": "GET",
                "route": "/things/new/v1", "description": "New operation.",
                "service_name": "things", "params": [],
            },
        },
        "class_name": "Things",
        "service_name": "things",
        "aliases": {"GetThings": "get_things", "NewOp": "new_op"},
    }
    result = update_existing_page(
        EXISTING_PAGE, module_data, scopes_map={"NewOp": ["things:read"]},
        added_ops=["NewOp"], removed_ops=["OldOp"],
    )
    assert "### GetThings" in result
    assert "### NewOp" in result
    assert "### OldOp" not in result
    assert "Sample_Code" in result
    assert "Things-READ-red" in result  # scope badge on new op
