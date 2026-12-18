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
