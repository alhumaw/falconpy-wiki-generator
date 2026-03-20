"""Tests for source_parser module."""
import textwrap
from wiki_generator.source_parser import parse_endpoint_file, parse_service_class, parse_all_sources


def test_parse_endpoint_file(tmp_path):
    ep_file = tmp_path / "_test.py"
    ep_file.write_text(textwrap.dedent('''\
        _test_endpoints = [
          [
            "GetThings",
            "GET",
            "/things/v1",
            "Get all things.",
            "things",
            [
              {
                "type": "string",
                "description": "Filter.",
                "name": "filter",
                "in": "query"
              }
            ]
          ],
          [
            "CreateThing",
            "POST",
            "/things/v1",
            "Create a thing.",
            "things",
            []
          ]
        ]
    '''))
    ops = parse_endpoint_file(str(ep_file))
    assert len(ops) == 2
    assert ops[0]["operation_id"] == "GetThings"
    assert ops[0]["http_method"] == "GET"
    assert ops[0]["route"] == "/things/v1"
    assert ops[0]["description"] == "Get all things."
    assert ops[0]["service_name"] == "things"
    assert len(ops[0]["params"]) == 1
    assert ops[0]["params"][0]["name"] == "filter"
    assert ops[1]["operation_id"] == "CreateThing"
    assert ops[1]["http_method"] == "POST"


def test_parse_endpoint_file_no_match(tmp_path):
    ep_file = tmp_path / "_empty.py"
    ep_file.write_text("# nothing here\n")
    ops = parse_endpoint_file(str(ep_file))
    assert ops == []


def test_parse_service_class(tmp_path):
    svc_file = tmp_path / "things.py"
    svc_file.write_text(textwrap.dedent('''\
        from ._service_class import ServiceClass

        class Things(ServiceClass):
            def get_things(self):
                return process_service_request(
                    calling_object=self,
                    operation_id="GetThings",
                )

            def create_thing(self):
                return process_service_request(
                    calling_object=self,
                    operation_id="CreateThing",
                )

            GetThings = get_things
            CreateThing = create_thing
    '''))
    result = parse_service_class(str(svc_file))
    assert result["class_name"] == "Things"
    assert result["aliases"]["GetThings"] == "get_things"
    assert result["aliases"]["CreateThing"] == "create_thing"


def test_parse_all_sources(tmp_path):
    # Set up directory structure
    src_dir = tmp_path / "src"
    ep_dir = src_dir / "_endpoint"
    ep_dir.mkdir(parents=True)

    # __init__.py should be skipped
    (ep_dir / "__init__.py").write_text("")

    # Endpoint file
    (ep_dir / "_things.py").write_text(textwrap.dedent('''\
        _things_endpoints = [
          [
            "GetThings",
            "GET",
            "/things/v1",
            "Get all things.",
            "things",
            []
          ]
        ]
    '''))

    # Service class file
    (src_dir / "things.py").write_text(textwrap.dedent('''\
        from ._service_class import ServiceClass

        class Things(ServiceClass):
            def get_things(self):
                pass

            GetThings = get_things
    '''))

    result = parse_all_sources(str(src_dir))
    assert "things" in result
    assert result["things"]["class_name"] == "Things"
    assert "GetThings" in result["things"]["operations"]
    assert result["things"]["aliases"]["GetThings"] == "get_things"


def test_parse_all_sources_missing_dir(tmp_path):
    result = parse_all_sources(str(tmp_path / "nonexistent"))
    assert result == {}
