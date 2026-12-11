"""Pydantic shapes for what the model must return. Anything else counts as invalid JSON."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Intent = Literal["installation_date", "battery_zero", "bill_higher", "feed_in_missing", "meter_reading",
                 "product_question", "contract_change", "cancellation_legal", "safety", "unknown"]
ToolName = Literal["get_account", "get_installation_status", "get_device_health", "get_billing_summary",
                   "get_feed_in_status", "search_help_center"]
Team = Literal["installation_scheduling", "field_service", "billing", "metering_grid", "contract_changes"]


class ToolRequest(BaseModel):
    """One lookup the model asks for; only search_help_center uses the query."""
    name: ToolName
    query: str = ""


class Understanding(BaseModel):
    """Answer of the 'understand' step: what the ticket is about and which lookups are needed."""
    intent: Intent
    language: Literal["de", "en"]
    entities: dict[str, str] = Field(default_factory=dict)
    tools: list[ToolRequest] = Field(default_factory=list, max_length=5)


class Decision(BaseModel):
    """Answer of the 'decide' step: what to do with the ticket and the texts for customer and staff."""
    action: Literal["AUTO_RESOLVE", "ROUTE", "ESCALATE"]
    team: Team | None = None
    reply_draft: str = ""
    case_summary: str = ""
    facts_used: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)

    @field_validator("team", mode="before")
    @classmethod
    def empty_team_is_none(cls, value):
        """Models often write "null" or "" as text when there is no team; treat that as no team."""
        if isinstance(value, str) and value.strip().lower() in ("", "null", "none", "n/a", "-"):
            return None
        return value
