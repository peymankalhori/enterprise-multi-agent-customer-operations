from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ApprovalStatus, WorkflowStatus


class WorkflowCreate(BaseModel):
    customer_id: int | None = Field(default=None, gt=0)
    user_message: str = Field(min_length=3, max_length=10000)


class WorkflowResponse(BaseModel):
    id: UUID
    thread_id: str
    customer_id: int | None
    status: WorkflowStatus
    final_response: str | None = None
    approval_request_id: UUID | None = None


class ApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workflow_run_id: UUID
    action_type: str
    reason: str
    payload: dict
    status: ApprovalStatus
    requested_by: str
    decided_by: str | None
    decision_note: str | None
    requested_at: datetime
    decided_at: datetime | None


class ApprovalDecision(BaseModel):
    note: str | None = Field(default=None, max_length=2000)
