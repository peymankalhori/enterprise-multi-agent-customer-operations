
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from langgraph.types import Command
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.database.session import get_db
from app.models.enums import ApprovalStatus, WorkflowStatus
from app.models.workflow import ApprovalRequest, WorkflowRun
from app.schemas.workflow import ApprovalDecision, ApprovalResponse
from app.security.operator import require_operator

router = APIRouter(prefix="/api/v1/approvals", tags=["Approvals"])


@router.get("", response_model=list[ApprovalResponse])
async def list_approvals(
    db: AsyncSession = Depends(get_db),
    operator_id: str = Depends(require_operator),
):
    result = await db.execute(
        select(ApprovalRequest)
        .where(ApprovalRequest.status == ApprovalStatus.PENDING)
        .order_by(ApprovalRequest.requested_at.asc())
    )
    return result.scalars().all()


async def _decide_and_resume(
    approval_id: UUID,
    decision: ApprovalStatus,
    payload: ApprovalDecision,
    request: Request,
    db: AsyncSession,
    operator_id: str,
):
    result = await db.execute(
        select(ApprovalRequest)
        .where(ApprovalRequest.id == approval_id)
        .with_for_update()
    )
    approval = result.scalar_one_or_none()

    if approval is None:
        raise HTTPException(
            status_code=404,
            detail="Approval request not found.",
        )

    if approval.status == ApprovalStatus.PENDING:
        workflow = await db.get(
            WorkflowRun,
            approval.workflow_run_id,
        )

        if workflow is None:
            raise HTTPException(
                status_code=404,
                detail="Related workflow not found.",
            )

        approval.status = decision
        approval.decided_by = operator_id
        approval.decision_note = payload.note
        approval.decided_at = datetime.now(timezone.utc)

        await db.commit()

    elif approval.status == decision:
        workflow = await db.get(
            WorkflowRun,
            approval.workflow_run_id,
        )

        if workflow is None:
            raise HTTPException(
                status_code=404,
                detail="Related workflow not found.",
            )

        # Release any transaction/lock before resuming the graph.
        await db.commit()

    else:
        raise HTTPException(
            status_code=409,
            detail="This approval request already has a different decision.",
        )

    graph = request.app.state.graph
    graph_config = {
        "configurable": {"thread_id": workflow.thread_id},
        "recursion_limit": settings.langgraph_recursion_limit,
    }

    try:
        resumed_state = await graph.ainvoke(
            Command(
                resume={
                    "approval_request_id": str(approval.id),
                    "decision": decision.value,
                }
            ),
            config=graph_config,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Decision was saved, but workflow resume failed. "
                "Retry the same decision endpoint."
            ),
        ) from exc

    interrupted = bool(resumed_state.get("__interrupt__"))

    workflow = await db.get(
        WorkflowRun,
        approval.workflow_run_id,
    )

    if workflow is None:
        raise HTTPException(
            status_code=404,
            detail="Related workflow not found.",
        )

    if interrupted:
        workflow.status = WorkflowStatus.WAITING_FOR_APPROVAL
        workflow.current_node = "approval_gate"
    else:
        state_status = resumed_state.get("status", "completed")
        workflow.status = (
            WorkflowStatus.FAILED
            if state_status == "failed"
            else WorkflowStatus.COMPLETED
        )
        workflow.current_node = "completed"
        workflow.final_response = resumed_state.get("final_response")
        workflow.completed_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(approval)

    return approval


@router.post("/{approval_id}/approve", response_model=ApprovalResponse)
async def approve_request(
    approval_id: UUID,
    payload: ApprovalDecision,
    request: Request,
    db: AsyncSession = Depends(get_db),
    operator_id: str = Depends(require_operator),
):
    return await _decide_and_resume(
        approval_id=approval_id,
        decision=ApprovalStatus.APPROVED,
        payload=payload,
        request=request,
        db=db,
        operator_id=operator_id,
    )


@router.post("/{approval_id}/reject", response_model=ApprovalResponse)
async def reject_request(
    approval_id: UUID,
    payload: ApprovalDecision,
    request: Request,
    db: AsyncSession = Depends(get_db),
    operator_id: str = Depends(require_operator),
):
    return await _decide_and_resume(
        approval_id=approval_id,
        decision=ApprovalStatus.REJECTED,
        payload=payload,
        request=request,
        db=db,
        operator_id=operator_id,
    )
