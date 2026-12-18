"""Global exception MCP tool registration."""

from __future__ import annotations

from typing import Literal

from mcp.server.mcpserver import Context, MCPServer

from dopesecurity.mcp_server.flightdeck.models import GlobalExceptionBody
from dopesecurity.mcp_server.schemas import GlobalExceptionItem, SuccessResult
from dopesecurity.mcp_server.services.global_exceptions import GlobalExceptionsPage
from dopesecurity.mcp_server.tools import get_app_context


def register_global_exception_tools(
    mcp: MCPServer,
    *,
    enable_mutations: bool = False,
    enable_destructive: bool = False,
) -> None:
    """Register global-exception read tools (always), write tools (when
    mutations are enabled), and destructive tools (when both flags are
    enabled)."""

    _register_read_tools(mcp)
    if enable_mutations:
        _register_write_tools(mcp)
        if enable_destructive:
            _register_destructive_tools(mcp)


def _register_read_tools(mcp: MCPServer) -> None:
    @mcp.tool(
        name="get_global_exception",
        description=(
            "Get one global exception by id. A global exception applies an action "
            "(ALLOW, BLOCK or WARNING) to categories and custom categories for the "
            "listed groups and users, across the listed policies."
        ),
    )
    async def get_global_exception(ctx: Context, global_exception_id: str) -> GlobalExceptionItem:
        return await get_app_context(ctx).global_exceptions.get(global_exception_id)

    @mcp.tool(
        name="list_global_exceptions",
        description=(
            "List global exceptions, optionally filtered by at most one of group or "
            "user (lists all when neither is given). Cursor-paginated: pass "
            "next_cursor back as after to get the next page."
        ),
    )
    async def list_global_exceptions(
        ctx: Context,
        group: str | None = None,
        user: str | None = None,
        first: int | None = None,
        after: str | None = None,
    ) -> GlobalExceptionsPage:
        return await get_app_context(ctx).global_exceptions.list(
            group=group, user=user, first=first, after=after
        )

    @mcp.tool(
        name="list_policy_global_exceptions",
        description=(
            "List the global exceptions that apply to a policy, by policy name. "
            "Cursor-paginated: pass next_cursor back as after to get the next page."
        ),
    )
    async def list_policy_global_exceptions(
        ctx: Context,
        policy_name: str,
        first: int | None = None,
        after: str | None = None,
    ) -> GlobalExceptionsPage:
        return await get_app_context(ctx).global_exceptions.list_for_policy(
            policy_name, first=first, after=after
        )


def _register_write_tools(mcp: MCPServer) -> None:
    @mcp.tool(
        name="create_global_exception",
        description=(
            "Create a global exception: apply an action (ALLOW, BLOCK or WARNING) "
            "to the given categories and custom categories for the given groups "
            "and users, across the given policies. Modifies tenant state."
        ),
    )
    async def create_global_exception(
        ctx: Context,
        name: str,
        action: Literal["ALLOW", "BLOCK", "WARNING"],
        categories: list[str] | None = None,
        custom_categories: list[str] | None = None,
        groups: list[str] | None = None,
        users: list[str] | None = None,
        policies: list[str] | None = None,
    ) -> GlobalExceptionItem:
        body = GlobalExceptionBody(
            name=name,
            action=action,
            categories=categories or [],
            customCategories=custom_categories or [],
            groups=groups or [],
            users=users or [],
            policies=policies or [],
        )
        return await get_app_context(ctx).global_exceptions.create(body)

    @mcp.tool(
        name="update_global_exception",
        description=(
            "Replace a global exception by id. This is a full replacement: any "
            "list you omit is cleared, so read the current exception with "
            "get_global_exception first and resend the fields to keep. Modifies "
            "tenant state."
        ),
    )
    async def update_global_exception(
        ctx: Context,
        global_exception_id: str,
        name: str,
        action: Literal["ALLOW", "BLOCK", "WARNING"],
        categories: list[str] | None = None,
        custom_categories: list[str] | None = None,
        groups: list[str] | None = None,
        users: list[str] | None = None,
        policies: list[str] | None = None,
    ) -> GlobalExceptionItem:
        body = GlobalExceptionBody(
            name=name,
            action=action,
            categories=categories or [],
            customCategories=custom_categories or [],
            groups=groups or [],
            users=users or [],
            policies=policies or [],
        )
        return await get_app_context(ctx).global_exceptions.update(global_exception_id, body)


def _register_destructive_tools(mcp: MCPServer) -> None:
    @mcp.tool(
        name="delete_global_exception",
        description=(
            "DESTRUCTIVE. Delete a global exception by id. Never use as a "
            "diagnostic step. Before calling, confirm the exact target with the "
            "user and wait for an explicit yes. Modifies tenant state."
        ),
    )
    async def delete_global_exception(ctx: Context, global_exception_id: str) -> SuccessResult:
        return await get_app_context(ctx).global_exceptions.delete(global_exception_id)
