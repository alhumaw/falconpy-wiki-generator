"""Tests for diff_engine module."""
from wiki_generator.diff_engine import module_to_wiki_filename, compute_diff


def test_module_to_wiki_filename():
    assert module_to_wiki_filename("hosts") == "Hosts"
    assert module_to_wiki_filename("cloud_aws_registration") == "Cloud-Aws-Registration"
    assert module_to_wiki_filename("api_integrations") == "Api-Integrations"


def test_module_to_wiki_filename_explicit_overrides():
    assert module_to_wiki_filename("cloud_google_cloud_registration") == "Cloud-GCP-Registration"
    assert module_to_wiki_filename("prevention_policies") == "Prevention-Policy"
    assert module_to_wiki_filename("sensor_update_policies") == "Sensor-Update-Policy"


def test_compute_diff_added_operation():
    source = {
        "hosts": {
            "operations": {"GetDeviceDetails": {}, "NewOp": {}},
            "class_name": "Hosts",
            "service_name": "hosts",
            "aliases": {},
        }
    }
    wiki = {
        "Hosts": {"wiki_filename": "Hosts", "operation_ids": ["GetDeviceDetails"]},
    }
    diff = compute_diff(source, wiki)
    assert "hosts" in diff
    assert diff["hosts"]["added"] == ["NewOp"]
    assert diff["hosts"]["removed"] == []
    assert diff["hosts"]["is_new_service"] is False


def test_compute_diff_removed_operation():
    source = {
        "hosts": {
            "operations": {"GetDeviceDetails": {}},
            "class_name": "Hosts",
            "service_name": "hosts",
            "aliases": {},
        }
    }
    wiki = {
        "Hosts": {"wiki_filename": "Hosts", "operation_ids": ["GetDeviceDetails", "OldOp"]},
    }
    diff = compute_diff(source, wiki)
    assert "hosts" in diff
    assert diff["hosts"]["added"] == []
    assert diff["hosts"]["removed"] == ["OldOp"]


def test_compute_diff_new_service():
    source = {
        "widgets": {
            "operations": {"GetWidgets": {}},
            "class_name": "Widgets",
            "service_name": "widgets",
            "aliases": {},
        }
    }
    wiki = {}
    diff = compute_diff(source, wiki)
    assert "widgets" in diff
    assert diff["widgets"]["is_new_service"] is True
    assert diff["widgets"]["added"] == ["GetWidgets"]
    assert diff["widgets"]["wiki_filename"] == "Widgets"


def test_compute_diff_no_changes():
    source = {
        "hosts": {
            "operations": {"GetDeviceDetails": {}},
            "class_name": "Hosts",
            "service_name": "hosts",
            "aliases": {},
        }
    }
    wiki = {
        "Hosts": {"wiki_filename": "Hosts", "operation_ids": ["GetDeviceDetails"]},
    }
    diff = compute_diff(source, wiki)
    assert diff == {}


def test_compute_diff_alias_not_reported_as_added():
    """When the wiki uses an alias name, it should NOT be reported as removed,
    and the endpoint op should NOT be reported as added."""
    source = {
        "hosts": {
            "operations": {"GetAWSAccountsMixin0": {}},
            "class_name": "Hosts",
            "service_name": "hosts",
            "aliases": {
                "GetAWSAccountsMixin0": "get_aws_accounts",
                "GetAWSAccounts": "get_aws_accounts",
            },
        }
    }
    wiki = {
        "Hosts": {"wiki_filename": "Hosts", "operation_ids": ["GetAWSAccounts"]},
    }
    diff = compute_diff(source, wiki)
    # Wiki has GetAWSAccounts which is an alias for the same method as
    # GetAWSAccountsMixin0, so no diff should be reported
    assert diff == {}


def test_compute_diff_alias_reverse_lookup():
    """Wiki uses the endpoint ID but aliases map a different name to same method."""
    source = {
        "things": {
            "operations": {"QueryThingsV2": {}},
            "class_name": "Things",
            "service_name": "things",
            "aliases": {
                "QueryThingsV2": "query_things",
                "QueryThings": "query_things",
            },
        }
    }
    wiki = {
        "Things": {"wiki_filename": "Things", "operation_ids": ["QueryThings"]},
    }
    diff = compute_diff(source, wiki)
    # QueryThings is an alias to query_things, same as QueryThingsV2, so no diff
    assert diff == {}


def test_compute_diff_case_insensitive_wiki_dir(tmp_path):
    (tmp_path / "Hosts.md").write_text("### GetDeviceDetails\n")
    source = {
        "hosts": {
            "operations": {"GetDeviceDetails": {}, "NewOp": {}},
            "class_name": "Hosts",
            "service_name": "hosts",
            "aliases": {},
        }
    }
    wiki = {
        "Hosts": {"wiki_filename": "Hosts", "operation_ids": ["GetDeviceDetails"]},
    }
    diff = compute_diff(source, wiki, wiki_dir=str(tmp_path))
    assert diff["hosts"]["wiki_filename"] == "Hosts"
    assert diff["hosts"]["added"] == ["NewOp"]
