import asyncio
from uuid import UUID

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.database.session import AsyncSessionLocal
from app.models.enums import ApprovalStatus, WorkflowStatus
from app.models.workflow import ApprovalRequest, WorkflowRun


MESSAGE = "لطفاً بازپرداخت وجه من را انجام بده."


async def verify_database(approval_id: UUID):
    async with AsyncSessionLocal() as db:
        approval = await db.get(ApprovalRequest, approval_id)
        assert approval is not None

        workflow = await db.get(
            WorkflowRun,
            approval.workflow_run_id,
        )
        assert workflow is not None

        assert approval.status == ApprovalStatus.REJECTED
        assert approval.decided_by == settings.operator_id
        assert workflow.status == WorkflowStatus.COMPLETED

        assert workflow.final_response is not None
        assert "رد شد" in workflow.final_response
        assert "هیچ عملیات مالی اجرا نشده" in workflow.final_response

        assert approval.payload["execution_enabled"] is False

        print("\n=== DATABASE VERIFICATION ===")
        print("APPROVAL:", approval.status.value)
        print("DECIDED BY:", approval.decided_by)
        print("WORKFLOW:", workflow.status.value)
        print("FINAL RESPONSE:", workflow.final_response)
        print("EXECUTION ENABLED:", approval.payload["execution_enabled"])


def main():
    token = settings.operator_api_token.get_secret_value()
    assert token, "OPERATOR_API_TOKEN is not configured."

    headers = {"X-Operator-Token": token}

    with TestClient(app) as client:

        # TEST 1: Unauthorized access
        print("\n========== TEST 1: API SECURITY ==========")

        unauthorized_list = client.get("/api/v1/approvals")
        assert unauthorized_list.status_code == 401

        print("PASS: Approval list rejects missing token.")

        unauthorized_reject = client.post(
            "/api/v1/approvals/00000000-0000-0000-0000-000000000001/reject",
            json={"note": "Unauthorized attempt."},
        )
        assert unauthorized_reject.status_code == 401

        print("PASS: Reject endpoint rejects missing token.")

        # Create a fresh workflow for rejection test.
        print("\n========== CREATE WORKFLOW ==========")

        create_response = client.post(
            "/api/v1/workflows",
            json={
                "customer_id": 1,
                "user_message": MESSAGE,
            },
        )

        print("HTTP STATUS:", create_response.status_code)
        print("RESPONSE:", create_response.text[:2000])

        assert create_response.status_code == 201, create_response.text

        workflow_data = create_response.json()

        assert workflow_data["status"] == WorkflowStatus.WAITING_FOR_APPROVAL.value
        assert workflow_data["approval_request_id"]

        approval_id = UUID(workflow_data["approval_request_id"])

        print("WORKFLOW:", workflow_data["id"])
        print("APPROVAL:", approval_id)

        # TEST 2: Reject and resume
        print("\n========== TEST 2: REJECT AND RESUME ==========")

        reject_response = client.post(
            f"/api/v1/approvals/{approval_id}/reject",
            headers=headers,
            json={"note": "Rejected in automated safety test."},
        )

        print("HTTP STATUS:", reject_response.status_code)
        print("RESPONSE:", reject_response.text[:2500])

        assert reject_response.status_code == 200, reject_response.text

        rejected_data = reject_response.json()

        assert rejected_data["status"] == ApprovalStatus.REJECTED.value
        assert rejected_data["decided_by"] == settings.operator_id

        print("PASS: Approval rejected and graph resumed.")

        # TEST 3: Conflicting decision
        print("\n========== TEST 3: CONFLICTING DECISION ==========")

        conflict_response = client.post(
            f"/api/v1/approvals/{approval_id}/approve",
            headers=headers,
            json={"note": "This conflicting decision must be blocked."},
        )

        print("HTTP STATUS:", conflict_response.status_code)
        print("RESPONSE:", conflict_response.text[:1500])

        assert conflict_response.status_code == 409, (
            "A conflicting decision was not blocked."
        )

        print("PASS: Conflicting approval decision rejected with HTTP 409.")

        # Confirm rejected request is no longer pending.
        pending_response = client.get(
            "/api/v1/approvals",
            headers=headers,
        )

        assert pending_response.status_code == 200
        assert not any(
            item["id"] == str(approval_id)
            for item in pending_response.json()
        )

        print("PASS: Rejected request is absent from pending list.")

    asyncio.run(verify_database(approval_id))

    print("\n==========================================")
    print("ALL THREE PHASE 12 TESTS PASSED")
    print("REJECTION AND RESUME: PASSED")
    print("API AUTHENTICATION: PASSED")
    print("CONFLICT PROTECTION: PASSED")
    print("NO REAL FINANCIAL ACTION EXECUTED.")
    print("==========================================")


if __name__ == "__main__":
    main()
