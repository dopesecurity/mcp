"""Integration scenario for the global exception tools (read + write)."""

from __future__ import annotations

import pytest

from .harness import IntegrationConfig, ToolError, integration, make_tag


async def test_global_exception_full_lifecycle(
    integration_config: IntegrationConfig,
) -> None:
    group = integration_config.test_group_email
    async with integration(integration_config) as (mcp, cleaner):
        policy = make_tag("gepolicy")
        await mcp.call("create_policy", {"policy_name": policy})
        cleaner.track_policy(policy)

        created = await mcp.call(
            "create_global_exception",
            {
                "name": make_tag("ge"),
                "action": "ALLOW",
                "groups": [group],
                "policies": [policy],
            },
        )
        ge_id = created["id"]
        cleaner.track_global_exception(ge_id)

        fetched = await mcp.call("get_global_exception", {"global_exception_id": ge_id})
        assert fetched["groups"] == [group.lower()]
        assert fetched["policies"] == [policy]
        assert "updated_at" in fetched

        by_policy = await mcp.call(
            "list_policy_global_exceptions", {"policy_name": policy}
        )
        assert ge_id in [item["id"] for item in by_policy["global_exceptions"]]

        by_group = await mcp.call(
            "list_global_exceptions", {"group": group, "first": 100}
        )
        assert ge_id in [item["id"] for item in by_group["global_exceptions"]]

        updated = await mcp.call(
            "update_global_exception",
            {
                "global_exception_id": ge_id,
                "name": make_tag("ge"),
                "action": "BLOCK",
                "policies": [policy],
            },
        )
        assert updated["action"] == "BLOCK"
        assert updated["groups"] == []

        await mcp.call("delete_global_exception", {"global_exception_id": ge_id})
        cleaner.global_exceptions.remove(ge_id)
        with pytest.raises(ToolError):
            await mcp.call("get_global_exception", {"global_exception_id": ge_id})
