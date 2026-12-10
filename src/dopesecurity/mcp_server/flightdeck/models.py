"""Wire-close Flightdeck models used by the API client."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

JsonObject = dict[str, Any]
JsonValue = Any


class TokenResponse(BaseModel):
    """OAuth client-credentials token response."""

    access_token: str
    token_type: str
    expires_in: float


class PageInfo(BaseModel):
    """Cursor pagination info as returned by Flightdeck."""

    model_config = ConfigDict(populate_by_name=True)

    end_cursor: str | None = Field(default=None, alias="endCursor")
    has_next_page: bool = Field(default=False, alias="hasNextPage")


class GlobalExceptionBody(BaseModel):
    """Create/replace body for a global exception (sent under `data`)."""

    model_config = ConfigDict(populate_by_name=True)

    name: str
    action: Literal["ALLOW", "BLOCK", "WARNING"]
    categories: list[str] = Field(default_factory=list)
    custom_categories: list[str] = Field(default_factory=list, alias="customCategories")
    groups: list[str] = Field(default_factory=list)
    users: list[str] = Field(default_factory=list)
    policies: list[str] = Field(default_factory=list)


class GlobalException(GlobalExceptionBody):
    """A global exception as returned by Flightdeck."""

    id: str
    updated_at: str = Field(alias="updatedAt")


class GlobalExceptionList(BaseModel):
    """List response payload (under `data`) with cursor pagination."""

    model_config = ConfigDict(populate_by_name=True)

    global_exceptions: list[GlobalException] = Field(alias="globalExceptions")
    page_info: PageInfo = Field(alias="pageInfo")
