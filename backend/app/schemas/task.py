from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class PlanStepSchema(BaseModel):
    step_index: int = Field(default=0, ge=0)
    tool: str = Field(..., min_length=1, max_length=100)
    arguments: dict[str, Any] = Field(default_factory=dict)
    description: str = Field(default="")


class ExecutionPlan(BaseModel):
    intent: str = Field(..., min_length=1, max_length=120)
    reply: str = Field(default="")
    language: str = Field(default="en")
    requires_tools: bool = Field(default=True)
    steps: list[PlanStepSchema] = Field(default_factory=list)


class TaskCreateRequest(BaseModel):
    user_input: str = Field(..., min_length=1)
    conversation_id: Optional[str] = None
    auto_execute: bool = True


class TaskConfirmRequest(BaseModel):
    approved: bool
    note: Optional[str] = None


class TaskStepOut(BaseModel):
    id: int
    step_index: int
    tool_name: str
    arguments: dict[str, Any]
    status: str
    permission_level: Literal["auto", "confirm", "blocked"] = "auto"
    result: Optional[dict[str, Any]] = None
    verified: bool = False
    verification_note: Optional[str] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class TaskOut(BaseModel):
    id: str
    conversation_id: Optional[str] = None
    title: str
    intent: str
    user_input: str
    status: str
    progress: float
    current_step: int
    total_steps: int
    error: Optional[str] = None
    summary: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    steps: list[TaskStepOut] = Field(default_factory=list)
