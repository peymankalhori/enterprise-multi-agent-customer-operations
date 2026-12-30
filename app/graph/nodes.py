import logging
from typing import Any

from app.agents.investigation.agent import InvestigationAgent
from app.agents.knowledge.agent import KnowledgeAgent
from app.agents.manager.agent import ManagerAgent
from app.database.session import AsyncSessionLocal
from app.graph.state import AgentState

logger = logging.getLogger(__name__)


async def manager_plan(state: AgentState) -> dict[str, Any]:
    return {
        "plan": ["investigation", "knowledge"],
        "status": "investigating",
    }


async def investigation_agent(state: AgentState) -> dict[str, Any]:
    user_message = state.get("user_message", "").strip()

    if not user_message:
        return {
            "investigation_status": "failed",
            "investigation_error": "User message is empty.",
            "investigation_result": {
                "status": "failed",
                "response": "",
                "executed_tools": [],
            },
        }

    try:
        agent = InvestigationAgent()

        async with AsyncSessionLocal() as db:
            result = await agent.run(
                user_message=user_message,
                db=db,
            )

        response = (result.get("response") or "").strip()
        agent_status = result.get("status", "unknown")

        if not response or agent_status not in {
            "completed",
            "max_tool_rounds_reached",
        }:
            return {
                "investigation_status": "failed",
                "investigation_error": (
                    f"Investigation Agent status: {agent_status}"
                ),
                "investigation_result": result,
            }

        return {
            "investigation_status": "completed",
            "investigation_error": None,
            "investigation_result": result,
        }

    except Exception as exc:
        logger.exception("Investigation Agent execution failed")
        return {
            "investigation_status": "failed",
            "investigation_error": str(exc),
            "investigation_result": {
                "status": "failed",
                "response": "",
                "executed_tools": [],
            },
        }


async def knowledge_agent(state: AgentState) -> dict[str, Any]:
    user_message = state.get("user_message", "").strip()

    if not user_message:
        return {
            "knowledge_status": "failed",
            "knowledge_error": "User message is empty.",
            "policy_result": {
                "status": "failed",
                "response": "",
                "sources": [],
                "retrieved_chunks": 0,
            },
        }

    try:
        agent = KnowledgeAgent(top_k=4)
        result = await agent.run(user_message=user_message)

        response = (result.get("response") or "").strip()
        agent_status = result.get("status", "unknown")

        if not response or agent_status not in {
            "completed",
            "no_evidence",
        }:
            return {
                "knowledge_status": "failed",
                "knowledge_error": (
                    f"Knowledge Agent status: {agent_status}"
                ),
                "policy_result": result,
            }

        return {
            "knowledge_status": "completed",
            "knowledge_error": None,
            "policy_result": result,
        }

    except Exception as exc:
        logger.exception("Knowledge Agent execution failed")
        return {
            "knowledge_status": "failed",
            "knowledge_error": str(exc),
            "policy_result": {
                "status": "failed",
                "response": "",
                "sources": [],
                "retrieved_chunks": 0,
            },
        }


async def manager_review(state: AgentState) -> dict[str, Any]:
    errors = []

    if state.get("investigation_status") != "completed":
        errors.append(
            state.get("investigation_error")
            or "Investigation Agent did not complete successfully."
        )

    if state.get("knowledge_status") != "completed":
        errors.append(
            state.get("knowledge_error")
            or "Knowledge Agent did not complete successfully."
        )

    investigation = state.get("investigation_result") or {}
    policy = state.get("policy_result") or {}

    if not (investigation.get("response") or "").strip():
        errors.append("Investigation result is empty.")

    if not (policy.get("response") or "").strip():
        errors.append("Knowledge result is empty.")

    if errors:
        return {
            "status": "failed",
            "errors": errors,
            "synthesis_status": "skipped",
            "synthesis_error": "Manager synthesis skipped due to failed input.",
            "final_response": (
                "در اجرای درخواست مشکلی رخ داد و نتیجه کامل نیست. "
                "لطفاً گزارش اجرای ایجنت‌ها بررسی شود."
            ),
            "needs_human_approval": False,
        }

    return {
        "status": "synthesizing",
        "errors": [],
    }


async def manager_synthesize(state: AgentState) -> dict[str, Any]:
    if state.get("status") != "synthesizing":
        return {}

    try:
        agent = ManagerAgent()

        result = await agent.run(
            user_message=state.get("user_message", ""),
            investigation_result=state.get("investigation_result") or {},
            policy_result=state.get("policy_result") or {},
        )

        response = (result.get("response") or "").strip()

        if result.get("status") != "completed" or not response:
            error = result.get("error") or "Manager synthesis failed."
            return {
                "manager_result": result,
                "synthesis_status": "failed",
                "synthesis_error": error,
                "status": "failed",
                "errors": [error],
                "final_response": (
                    "اطلاعات توسط ایجنت‌ها جمع‌آوری شد، اما تولید "
                    "پاسخ نهایی با مشکل مواجه شد. بررسی انسانی لازم است."
                ),
                "needs_human_approval": False,
            }

        policy = state.get("policy_result") or {}
        sources = policy.get("sources") or []

        synthetic_sources = [
            source for source in sources
            if source.get("synthetic") is True
        ]

        final_parts = [response]

        if synthetic_sources:
            final_parts.extend([
                "",
                "**هشدار درباره منابع:** بخشی از اسناد استفاده‌شده "
                "آزمایشی و مصنوعی هستند و نباید سیاست واقعی سازمان "
                "تلقی شوند.",
            ])

        if sources:
            source_labels = []
            for source in sources:
                label = (
                    f"{source.get('policy_id', 'unknown')} | "
                    f"{source.get('section', 'unknown')}"
                )
                if label not in source_labels:
                    source_labels.append(label)

            final_parts.extend([
                "",
                "**منابع بازیابی‌شده:**",
                *[f"- {label}" for label in source_labels],
            ])

        final_parts.extend([
            "",
            "هیچ اقدام مالی یا تغییری در اطلاعات مشتری توسط این "
            "فرایند اجرا نشده است.",
        ])

        return {
            "manager_result": result,
            "synthesis_status": "completed",
            "synthesis_error": None,
            "status": "completed",
            "errors": [],
            "final_response": "\n".join(final_parts),
            "needs_human_approval": False,
        }

    except Exception as exc:
        logger.exception("Manager synthesis failed")
        return {
            "synthesis_status": "failed",
            "synthesis_error": str(exc),
            "status": "failed",
            "errors": [str(exc)],
            "final_response": (
                "تولید پاسخ نهایی با خطا مواجه شد. "
                "بررسی انسانی لازم است."
            ),
            "needs_human_approval": False,
        }
