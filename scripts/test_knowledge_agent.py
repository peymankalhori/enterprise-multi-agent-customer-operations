import asyncio
import json

from app.agents.knowledge.agent import KnowledgeAgent


async def main():
    print("\n=== KNOWLEDGE AGENT TEST ===")

    agent = KnowledgeAgent(top_k=4)

    query = """
    طبق سیاست‌های موجود، در چه شرایطی مشتری می‌تواند
    درخواست بازپرداخت ثبت کند؟
    آیا هوش مصنوعی اجازه تأیید و اجرای بازپرداخت را دارد؟
    """

    result = await agent.run(query)

    print("\n=== KNOWLEDGE RESPONSE ===")
    print(result.get("response"))

    print("\n=== RETRIEVED SOURCES ===")
    print(
        json.dumps(
            result.get("sources", []),
            ensure_ascii=False,
            indent=2,
        )
    )

    print("\n=== EXECUTION SUMMARY ===")
    print("STATUS:", result.get("status"))
    print("RETRIEVED CHUNKS:", result.get("retrieved_chunks"))
    print("FINISH REASON:", result.get("finish_reason"))

    assert result["status"] == "completed", result
    assert result["response"].strip()
    assert len(result["sources"]) >= 1

    policy_ids = {
        source["policy_id"]
        for source in result["sources"]
    }

    assert "refund_policy" in policy_ids

    assert all(
        source["synthetic"] is True
        for source in result["sources"]
    )

    print("\nKNOWLEDGE_AGENT_TEST_PASSED")


if __name__ == "__main__":
    asyncio.run(main())
