"""Tests for global-exception MCP tool registration."""

from __future__ import annotations

import json

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import SecretStr

from dopesecurity.mcp_server.config import DEFAULT_BASE_URL, Settings
from dopesecurity.mcp_server.server import create_server

READ_TOOLS = {
    "get_global_exception",
    "list_global_exceptions",
    "list_policy_global_exceptions",
}
WRITE_TOOLS = {"create_global_exception", "update_global_exception"}
DESTRUCTIVE_TOOLS = {"delete_global_exception"}


def _settings(
    *, enable_mutations: bool = False, enable_destructive: bool = False
) -> Settings:
    return Settings.model_construct(
        _fields_set=None,
        client_id="test-client",
        client_secret=SecretStr("test-secret"),
        enable_mutations=enable_mutations,
        enable_destructive=enable_destructive,
        timeout_seconds=30.0,
        log_level="INFO",
        token_refresh_skew_seconds=60.0,
        api_base_url=DEFAULT_BASE_URL,
    )


def _tool_names(server: object) -> set[str]:
    tools = server._tool_manager.list_tools()  # type: ignore[attr-defined]
    return {t.name for t in tools}


def test_global_exception_read_tools_registered_when_mutations_disabled() -> None:
    names = _tool_names(create_server(_settings()))
    assert READ_TOOLS.issubset(names)
    assert WRITE_TOOLS.isdisjoint(names)
    assert DESTRUCTIVE_TOOLS.isdisjoint(names)


def test_global_exception_destructive_tool_absent_when_only_mutations_enabled() -> None:
    names = _tool_names(create_server(_settings(enable_mutations=True)))
    assert WRITE_TOOLS.issubset(names)
    assert DESTRUCTIVE_TOOLS.isdisjoint(names)


def test_global_exception_destructive_tool_present_when_both_enabled() -> None:
    server = create_server(_settings(enable_mutations=True, enable_destructive=True))
    assert DESTRUCTIVE_TOOLS.issubset(_tool_names(server))


def test_create_global_exception_requires_name_and_action() -> None:
    server = create_server(_settings(enable_mutations=True))
    tool = next(
        t for t in server._tool_manager.list_tools() if t.name == "create_global_exception"
    )
    assert tool.parameters["required"] == ["name", "action"]
    assert tool.parameters["properties"]["action"]["enum"] == ["ALLOW", "BLOCK", "WARNING"]


async def test_get_global_exception_without_id_is_rejected_at_the_boundary() -> None:
    server = create_server(_settings())
    with pytest.raises(ToolError, match="global_exception_id"):
        await server.call_tool("get_global_exception", {})


@pytest.mark.parametrize(
    "tool_name",
    [
        "get_global_exception",
        "list_global_exceptions",
        "list_policy_global_exceptions",
        "create_global_exception",
        "update_global_exception",
    ],
)
async def test_global_exception_output_schema_is_snake_case(tool_name: str) -> None:
    server = create_server(_settings(enable_mutations=True))
    tools = {t.name: t for t in await server.list_tools()}
    schema = json.dumps(tools[tool_name].output_schema)

    assert "custom_categories" in schema
    assert "updated_at" in schema
    assert "customCategories" not in schema
    assert "updatedAt" not in schema
