"""Tests for scope_extractor module."""
import pytest
from unittest.mock import patch, MagicMock
from wiki_generator.scope_extractor import get_operation_scopes, get_all_operation_scopes


def test_get_operation_scopes_parses_oastools_output():
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = '{"operation": {"operationId": "GetThings", "security": [{"oauth2": ["things:read"]}]}}'

    with patch("subprocess.run", return_value=mock_result):
        scopes = get_operation_scopes("/fake/spec", "GetThings")
        assert scopes == ["things:read"]


def test_get_operation_scopes_returns_empty_on_failure():
    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stdout = ""

    with patch("subprocess.run", return_value=mock_result):
        scopes = get_operation_scopes("/fake/spec", "Missing")
        assert scopes == []


def test_get_operation_scopes_multiple_scopes():
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = '{"operation": {"operationId": "DoThing", "security": [{"oauth2": ["devices:read", "devices:write"]}]}}'

    with patch("subprocess.run", return_value=mock_result):
        scopes = get_operation_scopes("/fake/spec", "DoThing")
        assert scopes == ["devices:read", "devices:write"]


def test_get_operation_scopes_invalid_json():
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "not json"

    with patch("subprocess.run", return_value=mock_result):
        scopes = get_operation_scopes("/fake/spec", "Bad")
        assert scopes == []


def test_get_all_operation_scopes_parses_jsonl():
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = (
        '{"operation": {"operationId": "Op1", "security": [{"oauth2": ["a:read"]}]}}\n'
        '{"operation": {"operationId": "Op2", "security": [{"oauth2": ["b:write"]}]}}\n'
    )

    with patch("subprocess.run", return_value=mock_result):
        result = get_all_operation_scopes("/fake/spec")
        assert result == {"Op1": ["a:read"], "Op2": ["b:write"]}


def test_get_all_operation_scopes_returns_empty_on_failure():
    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stdout = ""

    with patch("subprocess.run", return_value=mock_result):
        result = get_all_operation_scopes("/fake/spec")
        assert result == {}
