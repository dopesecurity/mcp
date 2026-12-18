"""Tests for the GlobalExceptionsService (HTTP mocked at the httpx boundary)."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from pydantic import SecretStr

from dopesecurity.mcp_server.auth import FlightdeckTokenManager
from dopesecurity.mcp_server.config import DEFAULT_BASE_URL, Settings
from dopesecurity.mcp_server.errors import InvalidToolInputError
from dopesecurity.mcp_server.flightdeck.client import FlightdeckClient
from dopesecurity.mcp_server.flightdeck.models import GlobalExceptionBody
from dopesecurity.mcp_server.services.global_exceptions import GlobalExceptionsService

GE: dict[str, Any] = {
    "id": "ge1",
    "name": "EMEA Socials Allowed",
    "action": "ALLOW",
    "categories": ["Gambling"],
    "customCategories": ["Socials"],
    "groups": ["emea-sales@acme.com"],
    "users": [],
    "policies": ["Germany"],
    "updatedAt": "2026-12-07T14:40:07.123456Z",
}


def _settings() -> Settings:
    return Settings.model_construct(
        _fields_set=None,
        client_id="test-client",
        client_secret=SecretStr("test-secret"),
        enable_mutations=False,
        timeout_seconds=30.0,
        log_level="INFO",
        token_refresh_skew_seconds=60.0,
        api_base_url=DEFAULT_BASE_URL,
    )


async def _run(
    respond: Callable[[httpx.Request], httpx.Response],
    call: Callable[[GlobalExceptionsService], Any],
) -> tuple[Any, httpx.Request]:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/partner/oauth/token"):
            return httpx.Response(
                200, json={"access_token": "tok", "token_type": "bearer", "expires_in": 3600}
            )
        seen.append(request)
        return respond(request)

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url=DEFAULT_BASE_URL
    ) as http:
        tokens = FlightdeckTokenManager(http=http, settings=_settings())
        service = GlobalExceptionsService(FlightdeckClient(http=http, token_manager=tokens))
        result = await call(service)
    return result, seen[0]


def _ok(payload: Any) -> Callable[[httpx.Request], httpx.Response]:
    return lambda _request: httpx.Response(200, json=payload)


_LIST = {
    "data": {
        "globalExceptions": [GE],
        "pageInfo": {"endCursor": "cur2", "hasNextPage": True},
    }
}


async def test_get_returns_global_exception_for_quoted_id() -> None:
    result, request = await _run(
        _ok({"data": {"globalException": GE}}), lambda s: s.get("a/b")
    )

    assert request.method == "GET"
    assert request.url.raw_path == b"/v1/global_exceptions/a%2Fb"
    assert result.id == "ge1"
    assert result.custom_categories == ["Socials"]
    assert result.model_dump()["updated_at"] == GE["updatedAt"]
    assert "customCategories" not in result.model_dump(by_alias=True)


async def test_list_all_passes_cursor_and_returns_next_cursor() -> None:
    result, request = await _run(_ok(_LIST), lambda s: s.list(first=1, after="cur1"))

    assert request.url.path == "/v1/global_exceptions"
    assert dict(request.url.params) == {"first": "1", "after": "cur1"}
    assert [g.id for g in result.global_exceptions] == ["ge1"]
    assert result.next_cursor == "cur2"


async def test_list_last_page_has_no_next_cursor() -> None:
    last = {
        "data": {
            "globalExceptions": [],
            "pageInfo": {"endCursor": "cur9", "hasNextPage": False},
        }
    }
    result, _ = await _run(_ok(last), lambda s: s.list())

    assert result.next_cursor is None


async def test_list_by_group_and_by_user_send_filter() -> None:
    _, by_group = await _run(_ok(_LIST), lambda s: s.list(group="g@acme.com"))
    _, by_user = await _run(_ok(_LIST), lambda s: s.list(user="u@acme.com"))

    assert dict(by_group.url.params) == {"group": "g@acme.com"}
    assert dict(by_user.url.params) == {"user": "u@acme.com"}


async def test_list_rejects_group_and_user_together() -> None:
    def unreachable(_request: httpx.Request) -> httpx.Response:
        raise AssertionError("no request expected")

    with pytest.raises(InvalidToolInputError):
        await _run(unreachable, lambda s: s.list(group="g@acme.com", user="u@acme.com"))


async def test_list_for_policy_quotes_policy_name() -> None:
    result, request = await _run(_ok(_LIST), lambda s: s.list_for_policy("My Policy", first=5))

    assert request.url.raw_path == b"/v1/policies/My%20Policy/global_exceptions?first=5"
    assert result.next_cursor == "cur2"


async def test_create_posts_body_under_data_with_wire_names() -> None:
    body = GlobalExceptionBody(
        name="n", action="BLOCK", customCategories=["Socials"], policies=["Germany"]
    )
    result, request = await _run(_ok({"data": {"globalException": GE}}), lambda s: s.create(body))

    assert request.method == "POST"
    assert request.url.path == "/v1/global_exceptions"
    assert json.loads(request.content) == {
        "data": {
            "name": "n",
            "action": "BLOCK",
            "categories": [],
            "customCategories": ["Socials"],
            "groups": [],
            "users": [],
            "policies": ["Germany"],
        }
    }
    assert result.id == "ge1"


async def test_update_puts_whole_body_to_id() -> None:
    body = GlobalExceptionBody(name="n", action="WARNING")
    result, request = await _run(
        _ok({"data": {"globalException": GE}}), lambda s: s.update("ge1", body)
    )

    assert request.method == "PUT"
    assert request.url.path == "/v1/global_exceptions/ge1"
    assert json.loads(request.content)["data"]["action"] == "WARNING"
    assert result.name == "EMEA Socials Allowed"


async def test_delete_sends_delete_to_id() -> None:
    result, request = await _run(_ok({"data": {}}), lambda s: s.delete("ge1"))

    assert request.method == "DELETE"
    assert request.url.path == "/v1/global_exceptions/ge1"
    assert "ge1" in result.message
