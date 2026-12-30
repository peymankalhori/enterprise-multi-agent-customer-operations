import asyncio
import json

from app.agents.investigation.agent import InvestigationAgent
from app.database.session import AsyncSessionLocal


async def main():
    print("\n=== REAL INVESTIGATION AGENT TEST ===")

    user_message = """
    لطفاً مشتری با کد CUST-1001 را بررسی کن.
    اطلاعات مشتری، سفارش‌ها، پرداخت‌ها و تیکت‌های پشتیبانی
    او را پیدا کن و یک گزارش خلاصه فارسی ارائه بده.
    اگر داده‌ای وجود ندارد، صریحاً اعلام کن.
    """

    agent = InvestigationAgent(max_tool_rounds=5)

    async with AsyncSessionLocal() as db:
        result = await agent.run(
            user_message=user_message,
            db=db,
        )

    print("\n=== AGENT RESPONSE ===")
    print(result["response"])

    print("\n=== EXECUTED TOOLS ===")
    print(
        json.dumps(
            result["executed_tools"],
            ensure_ascii=False,
            indent=2,
        )
    )

    print("\n=== EXECUTION SUMMARY ===")
    print("STATUS:", result["status"])
    print("TOOL ROUNDS:", result["tool_rounds"])
    print("TOOLS EXECUTED:", len(result["executed_tools"]))

    assert result["status"] in {
        "completed",
        "max_tool_rounds_reached",
    }

    assert len(result["executed_tools"]) >= 1

    tool_names = {
        item["tool_name"]
        for item in result["executed_tools"]
    }

    assert "lookup_customer" in tool_names

    print("\nINVESTIGATION_AGENT_TEST_PASSED")


if __name__ == "__main__":
    asyncio.run(main())