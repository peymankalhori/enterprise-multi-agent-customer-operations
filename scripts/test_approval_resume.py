import asyncio
from uuid import UUID

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.database.session import AsyncSessionLocal
from app.models.enums import ApprovalStatus, WorkflowStatus
from app.models.workflow import ApprovalRequest, WorkflowRun


APPROVAL_ID = UUID("bc33105f-12fd-4623-85ae-637f019551c7")


async def verify_database():
    async with AsyncSessionLocal() as db:
        approval = await db.get(ApprovalRequest, APPROVAL_ID)
        assert approval is not None

        workflow = await db.get(
            WorkflowRun,
            approval.workflow_run_id,
        )
        assert workflow is not None

        assert approval.status == ApprovalStatus.APPROVED
        assert approval.decided_by == settings.operator_id
        assert workflow.status == WorkflowStatus.COMPLETED

        assert workflow.final_response is not None
        assert "هیچ بازپرداخت واقعی انجام نشده" in workflow.final_response

        assert approval.payload["execution_enabled"] is False

        print("\n=== DATABASE VERIFICATION ===")
        print("APPROVAL:", approval.status.value)
        print("DECIDED BY:", approval.decided_by)
        print("WORKFLOW:", workflow.status.value)
        print("FINAL RESPONSE:", workflow.final_response)
        print("EXECUTION ENABLED:", approval.payload["execution_enabled"])


def main():
    token = settings.operator_api_token.get_secret_value()
    headers = {"X-Operator-Token": token}

    with TestClient(app) as client:
        print("=== APPROVE REQUEST ===")

        response = client.post(
            f"/api/v1/approvals/{APPROVAL_ID}/approve",
            headers=headers,
            json={"note": "Approved for workflow simulation test."},
        )

        print("HTTP STATUS:", response.status_code)
        print("RESPONSE:", response.text[:3000])

        assert response.status_code == 200, response.text

        data = response.json()
        assert data["status"] == ApprovalStatus.APPROVED.value

        print("\n=== PENDING APPROVALS ===")
        pending = client.get(
            "/api/v1/approvals",
            headers=headers,
        )

        assert pending.status_code == 200
        assert not any(
            item["id"] == str(APPROVAL_ID)
            for item in pending.json()
        )

        print("APPROVED REQUEST REMOVED FROM PENDING LIST.")

    asyncio.run(verify_database())

    print("\nPHASE_12_APPROVAL_RESUME_TEST_PASSED")
    print("NO REAL REFUND WAS EXECUTED.")


if __name__ == "__main__":
    main()
