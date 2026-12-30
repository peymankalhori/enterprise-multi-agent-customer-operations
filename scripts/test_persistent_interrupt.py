import asyncio
import sys
import uuid
from typing import Any, TypedDict

if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from sqlalchemy.engine import make_url

from app.core.config import settings


class ApprovalTestState(TypedDict, total=False):
    status: str
    decision: dict[str, Any]


def approval_node(state: ApprovalTestState):
    decision = interrupt(
        {
            "type": "human_approval",
            "message": "Approval is required to continue.",
            "action": "simulated_refund",
        }
    )

    return {
        "status": "resumed",
        "decision": decision,
    }


def build_test_graph(checkpointer):
    builder = StateGraph(ApprovalTestState)

    builder.add_node("approval", approval_node)
    builder.add_edge(START, "approval")
    builder.add_edge("approval", END)

    return builder.compile(checkpointer=checkpointer)


def get_checkpoint_url() -> str:
    url = make_url(settings.database_url).set(
        drivername="postgresql"
    )
    return url.render_as_string(hide_password=False)


async def main():
    thread_id = f"interrupt-test-{uuid.uuid4()}"
    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    print("THREAD ID:", thread_id)

    # First connection: start graph and interrupt it.
    async with AsyncPostgresSaver.from_conn_string(
        get_checkpoint_url()
    ) as checkpointer:
        await checkpointer.setup()

        graph = build_test_graph(checkpointer)

        paused_result = await graph.ainvoke(
            {"status": "waiting"},
            config=config,
        )

        interrupts = paused_result.get("__interrupt__", [])

        print("INTERRUPTS:", interrupts)

        assert len(interrupts) == 1
        assert interrupts[0].value["action"] == "simulated_refund"

        saved_state = await graph.aget_state(config)

        print("PAUSED NEXT NODES:", saved_state.next)
        print("PAUSED STATE:", saved_state.values)

        assert saved_state.next == ("approval",)

        print("GRAPH_INTERRUPTED_AND_CHECKPOINTED")

    # The first connection is now closed.
    # Reopen PostgreSQL checkpointer and resume the same thread.
    async with AsyncPostgresSaver.from_conn_string(
        get_checkpoint_url()
    ) as checkpointer:
        graph = build_test_graph(checkpointer)

        final_result = await graph.ainvoke(
            Command(
                resume={
                    "approved": True,
                    "note": "Approved by test operator.",
                }
            ),
            config=config,
        )

        print("RESUMED RESULT:", final_result)

        assert final_result["status"] == "resumed"
        assert final_result["decision"]["approved"] is True

        final_state = await graph.aget_state(config)

        print("FINAL STATE:", final_state.values)
        print("FINAL NEXT NODES:", final_state.next)

        assert final_state.next == ()

    print("PERSISTENT_INTERRUPT_RESUME_PASSED")


if __name__ == "__main__":
    asyncio.run(main())
