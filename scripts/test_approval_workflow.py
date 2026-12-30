import asyncio
from uuid import UUID

from fastapi.testclient import TestClient

# Import app first: configures Windows SelectorEventLoop.
from app.main import app
from app.core.config import settings
from app.database.session import AsyncSessionLocal
from app.models.enums import ApprovalStatus, WorkflowStatus
from app.models.workflow import ApprovalRequest, WorkflowRun


MESSAGE = "لطفاً بازپرداخت وجه من را انجام بده."


async def verify_database(workflow_id: UUID, approval_id: UUID):
    async with AsyncSessionLocal() as db:
        workflow = await db.get(WorkflowRun, workflow_id)
        approval = await db.get(ApprovalRequest, approval_id)

        assert workflow is not None, "Workflow not found in PostgreSQL."
        assert approval is not None, "Approval not found in PostgreSQL."

        assert workflow.status == WorkflowStatus.WAITING_FOR_APPROVAL
        assert approval.status == ApprovalStatus.PENDING
        assert approval.workflow_run_id == workflow_id
        assert approval.action_type == "simulated_refund"

        print("\n=== DATABASE VERIFICATION ===")
        print("WORKFLOW STATUS:", workflow.status.value)
        print("APPROVAL STATUS:", approval.status.value)
        print("ACTION TYPE:", approval.action_type)
        print("REQUESTED BY:", approval.requested_by)
        print("PAYLOAD:", approval.payload)


def main():
    token = settings.operator_api_token.get_secret_value()
    assert token, "OPERATOR_API_TOKEN is not configured."

    headers = {"X-Operator-Token": token}

    with TestClient(app) as client:
        print("=== CREATE WORKFLOW ===")

        response = client.post(
            "/api/v1/workflows",
            json={
                "customer_id": 1,
                "user_message": MESSAGE,
            },
        )

        print("HTTP STATUS:", response.status_code)
        print("RESPONSE:", response.text[:3000])

        assert response.status_code == 201, (
            f"Workflow creation failed: {response.text}"
        )

        data = response.json()

        workflow_id = UUID(data["id"])
        approval_id = data["approval_request_id"]

        assert approval_id, "No approval_request_id returned."
        approval_id = UUID(approval_id)

        assert data["status"] == WorkflowStatus.WAITING_FOR_APPROVAL.value

        print("\n=== PENDING APPROVAL API ===")

        pending_response = client.get(
            "/api/v1/approvals",
            headers=headers,
        )

        print("HTTP STATUS:", pending_response.status_code)
        assert pending_response.status_code == 200

        pending_items = pending_response.json()
        matching = [
            item for item in pending_items
            if item["id"] == str(approval_id)
        ]

        assert matching, "Approval not found in pending approvals API."
        assert matching[0]["status"] == ApprovalStatus.PENDING.value

        print("PENDING APPROVAL FOUND:", approval_id)

    asyncio.run(verify_database(workflow_id, approval_id))

    print("\nPHASE_12_APPROVAL_PAUSE_TEST_PASSED")
    print("NO APPROVAL DECISION WAS MADE.")
    print("NO FINANCIAL ACTION WAS EXECUTED.")


if __name__ == "__main__":
    main()
