from typing import Any, Literal, TypedDict


class AgentState(TypedDict, total=False):
    request_id: str
    workflow_run_id: str
    approval_request_id: str | None

    customer_id: int | None
    user_message: str

    plan: list[str]

    investigation_result: dict[str, Any]
    policy_result: dict[str, Any]
    manager_result: dict[str, Any]

    investigation_status: str
    knowledge_status: str
    synthesis_status: str

    investigation_error: str | None
    knowledge_error: str | None
    synthesis_error: str | None

    errors: list[str]

    needs_human_approval: bool
    approval_status: str | None
    approval_decision_note: str | None

    final_response: str | None

    status: Literal[
        "planning",
        "investigating",
        "reviewing",
        "synthesizing",
        "waiting_for_approval",
        "completed",
        "failed",
    ]