"""
Pydantic schemas for Natural-Language Assistant endpoints and data structures.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AssistantChatMessage(BaseModel):
    role: str = Field(..., description="Role of the message author: 'user' or 'assistant'")
    content: str = Field(..., description="Text content of the message")


class AssistantAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000, description="Plain-language question about metrics")
    conversation_id: Optional[str] = Field(None, description="Optional client-provided or session UUID")
    history: Optional[List[AssistantChatMessage]] = Field(default_factory=list, description="Recent conversation turns (capped at 6)")


class AssistantToolCall(BaseModel):
    tool_name: str = Field(..., description="Name of the platform service tool invoked")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Arguments supplied to the tool")


class AssistantCitation(BaseModel):
    title: str = Field(..., description="Human-readable title for citation chip")
    metric: str = Field(..., description="Metric key: 'representation', 'pay_gap', 'attrition', 'promotion_gap', 'benchmarks', etc.")
    dimension: Optional[str] = Field(None, description="Demographic dimension if applicable (e.g. 'gender', 'ethnicity')")
    url: str = Field(..., description="Deep-link target path within the dashboard")


class AssistantAskResponse(BaseModel):
    answer: str = Field(..., description="Evidence-grounded response or abstention notice")
    status: str = Field("ok", description="Status code: 'ok', 'abstained', 'provider_unavailable', or 'disabled'")
    grounded: bool = Field(True, description="Whether all numeric statements were validated against tool data")
    tools_called: List[AssistantToolCall] = Field(default_factory=list, description="Read-only tools called during generation")
    citations: List[AssistantCitation] = Field(default_factory=list, description="Deep-link citations to dashboard views")
    disclaimer: str = Field(
        "AI-generated response grounded exclusively in verified platform metrics. Verify against dashboard.",
        description="Mandatory transparency notice",
    )
    conversation_id: str = Field(..., description="UUID identifying the conversation context")


class AssistantSuggestionsResponse(BaseModel):
    suggestions: List[str] = Field(..., description="Suggested plain-language questions based on available metrics")
    dataset_id: Optional[str] = Field(None, description="UUID of the latest active dataset")
    as_of_date: Optional[str] = Field(None, description="Snapshot date of the active dataset")
