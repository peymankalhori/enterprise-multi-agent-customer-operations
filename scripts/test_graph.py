import asyncio
import uuid
import json

from app.graph.builder import build_graph


async def main():
    graph = build_graph()

    initial_state = {
        "request_id": str(uuid.uuid4()),
        "customer_id": 1,
        "user_message": (
            "من مشتری با شناسه CUST-1001 هستم. "
            "لطفاً وضعیت سفارش‌ها، پرداخت‌ها و تیکت‌های پشتیبانی من "
            "را بررسی کن. همچنین طبق سیاست‌های موجود، شرایط "
            "درخواست بازپرداخت را توضیح بده."
        ),
        "errors": [],
    }

    print("\n=== PHASE 11: MANAGER SYNTHESIS ===")

    result = await graph.ainvoke(initial_state)

    print("\n=== AGENT STATUSES ===")
    print("INVESTIGATION:", result.get("investigation_status"))
    print("KNOWLEDGE:", result.get("knowledge_status"))
    print("SYNTHESIS:", result.get("synthesis_status"))

    print("\n=== MANAGER RESULT ===")
    print(json.dumps(
        result.get("manager_result", {}),
        ensure_ascii=False,
        indent=2,
        default=str,
    ))

    print("\n=== FINAL STATUS ===")
    print("STATUS:", result.get("status"))
    print("ERRORS:", result.get("errors"))

    print("\n=== FINAL RESPONSE ===")
    final_response = result.get("final_response") or ""
    print(final_response)

    assert result.get("investigation_status") == "completed", (
        result.get("investigation_error")
    )

    assert result.get("knowledge_status") == "completed", (
        result.get("knowledge_error")
    )

    assert result.get("synthesis_status") == "completed", (
        result.get("synthesis_error")
    )

    assert result.get("status") == "completed"
    assert final_response.strip()

    assert "### نتیجه بررسی اطلاعات مشتری" not in final_response
    assert "### نتیجه بررسی دانش و سیاست‌ها" not in final_response

    assert "اقدام مالی" in final_response

    policy_sources = (
        result.get("policy_result", {}).get("sources") or []
    )

    if any(source.get("synthetic") is True for source in policy_sources):
        assert "آزمایشی" in final_response or "مصنوعی" in final_response

    print("\nPHASE_11_MANAGER_SYNTHESIS_TEST_PASSED")


if __name__ == "__main__":
    asyncio.run(main())
