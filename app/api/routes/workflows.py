
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.database.session import get_db
from app.models.customer import Customer
from app.models.enums import ApprovalStatus, WorkflowStatus
from app.models.workflow import ApprovalRequest, WorkflowRun
from app.schemas.workflow import WorkflowCreate, WorkflowResponse

router = APIRouter(prefix="/api/v1/workflows", tags=["Workflows"])


@router.post(
    "",
    response_model=WorkflowResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_workflow(
    payload: WorkflowCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    if payload.customer_id is not None:
        customer = await db.get(Customer, payload.customer_id)
        if customer is None:
            raise HTTPException(
                status_code=404,
                detail="Customer not found.",
            )

    workflow_id = uuid4()
    thread_id = str(workflow_id)

    workflow = WorkflowRun(
        id=workflow_id,
        thread_id=thread_id,
        customer_id=payload.customer_id,
        request_text=payload.user_message,
        status=WorkflowStatus.RUNNING,
        current_node="manager_plan",
    )

    db.add(workflow)
    await db.commit()
    await db.refresh(workflow)

    graph = request.app.state.graph
    graph_config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": settings.langgraph_recursion_limit,
    }

    initial_state = {
        "request_id": thread_id,
        "workflow_run_id": str(workflow_id),
        "customer_id": payload.customer_id,
        "user_message": payload.user_message,
        "plan": [],
        "errors": [],
        "needs_human_approval": False,
        "status": "planning",
    }

    try:
        result = await graph.ainvoke(
            initial_state,
            config=graph_config,
        )

        interrupted = bool(result.get("__interrupt__"))
        approval_id = None

        if interrupted:
            approval_result = await db.execute(
                select(ApprovalRequest)
                .where(
                    ApprovalRequest.workflow_run_id == workflow_id,
                    ApprovalRequest.status == ApprovalStatus.PENDING,
                )
                .order_by(ApprovalRequest.requested_at.desc())
                .limit(1)
            )
            approval = approval_result.scalar_one_or_none()

            workflow.status = WorkflowStatus.WAITING_FOR_APPROVAL
            workflow.current_node = "approval_gate"
            workflow.final_response = (
                "درخواست شما ثبت شده و در انتظار تصمیم اپراتور است."
            )

            if approval is not None:
                approval_id = approval.id

        else:
            result_status = result.get("status", "completed")

            workflow.status = (
                WorkflowStatus.FAILED
                if result_status == "failed"
                else WorkflowStatus.COMPLETED
            )
            workflow.final_response = result.get("final_response")
            workflow.current_node = "completed"
            workflow.completed_at = datetime.now(timezone.utc)
            approval_id = result.get("approval_request_id")

        await db.commit()
        await db.refresh(workflow)

        return WorkflowResponse(
            id=workflow.id,
            thread_id=workflow.thread_id,
            customer_id=workflow.customer_id,
            status=workflow.status,
            final_response=workflow.final_response,
            approval_request_id=approval_id,
        )

    except Exception as exc:
        await db.rollback()

        workflow = await db.get(WorkflowRun, workflow_id)
        if workflow is not None:
            workflow.status = WorkflowStatus.FAILED
            workflow.error_message = str(exc)[:2000]
            workflow.completed_at = datetime.now(timezone.utc)
            await db.commit()

        raise HTTPException(
            status_code=500,
            detail="Workflow execution failed.",
        ) from exc
