"""Global exception service backed by the Flightdeck partner API."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel

from dopesecurity.mcp_server.errors import InvalidToolInputError
from dopesecurity.mcp_server.flightdeck.client import FlightdeckClient
from dopesecurity.mcp_server.flightdeck.models import GlobalExceptionBody
from dopesecurity.mcp_server.schemas import (
    GlobalExceptionItem,
    PageInfo,
    SuccessResult,
    strip_data,
)


class GlobalExceptionsPage(BaseModel):
    """One page of global exceptions; pass `next_cursor` back as `after`."""

    global_exceptions: list[GlobalExceptionItem]
    next_cursor: str | None = None


def _page_params(first: int | None, after: str | None) -> dict[str, Any]:
    params: dict[str, Any] = {}
    if first is not None:
        params["first"] = first
    if after is not None:
        params["after"] = after
    return params


def _to_page(payload: Any) -> GlobalExceptionsPage:
    data = strip_data(payload)
    page_info = PageInfo.model_validate(data["pageInfo"])
    return GlobalExceptionsPage(
        global_exceptions=[
            GlobalExceptionItem.model_validate(item) for item in data["globalExceptions"]
        ],
        next_cursor=page_info.end_cursor if page_info.has_next_page else None,
    )


def _to_item(payload: Any) -> GlobalExceptionItem:
    return GlobalExceptionItem.model_validate(strip_data(payload)["globalException"])


def _body(body: GlobalExceptionBody) -> Mapping[str, Any]:
    return {"data": body.model_dump(by_alias=True)}


class GlobalExceptionsService:
    def __init__(self, flightdeck: FlightdeckClient) -> None:
        self._flightdeck = flightdeck

    async def get(self, global_exception_id: str) -> GlobalExceptionItem:
        return _to_item(await self._flightdeck.get_global_exception(global_exception_id))

    async def list(
        self,
        *,
        group: str | None = None,
        user: str | None = None,
        first: int | None = None,
        after: str | None = None,
    ) -> GlobalExceptionsPage:
        if group is not None and user is not None:
            raise InvalidToolInputError("Provide at most one of group or user")
        params = _page_params(first, after)
        if group is not None:
            params["group"] = group
        if user is not None:
            params["user"] = user
        return _to_page(await self._flightdeck.list_global_exceptions(params))

    async def list_for_policy(
        self,
        policy_name: str,
        *,
        first: int | None = None,
        after: str | None = None,
    ) -> GlobalExceptionsPage:
        payload = await self._flightdeck.list_policy_global_exceptions(
            policy_name, _page_params(first, after)
        )
        return _to_page(payload)

    async def create(self, body: GlobalExceptionBody) -> GlobalExceptionItem:
        return _to_item(await self._flightdeck.create_global_exception(_body(body)))

    async def update(
        self, global_exception_id: str, body: GlobalExceptionBody
    ) -> GlobalExceptionItem:
        payload = await self._flightdeck.update_global_exception(
            global_exception_id, _body(body)
        )
        return _to_item(payload)

    async def delete(self, global_exception_id: str) -> SuccessResult:
        await self._flightdeck.delete_global_exception(global_exception_id)
        return SuccessResult(message=f"Global exception {global_exception_id!r} deleted")
