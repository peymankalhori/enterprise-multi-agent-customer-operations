import asyncio
import json

from app.providers.cloudflare import CloudflareProvider


async def main():
    provider = CloudflareProvider()

    print("\n=== TEST 1: PERSIAN CHAT ===")

    result = await provider.chat(
        messages=[
            {
                "role": "system",
                "content": "You are a helpful Persian customer support assistant.",
            },
            {
                "role": "user",
                "content": "در یک جمله بگو نقش یک سیستم پشتیبانی مشتری چیست؟",
            },
        ]
    )

    message = result["choices"][0]["message"]

    print("MODEL:", result.get("model"))
    print("ANSWER:", message.get("content"))
    print("USAGE:", json.dumps(result.get("usage"), ensure_ascii=False))

    print("\n=== TEST 2: FUNCTION CALLING ===")

    tools = [
        {
            "type": "function",
            "function": {
                "name": "lookup_customer",
                "description": "Look up a customer using their customer ID.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "customer_id": {
                            "type": "string",
                            "description": "Unique customer identifier",
                        }
                    },
                    "required": ["customer_id"],
                    "additionalProperties": False,
                },
            },
        }
    ]

    result = await provider.chat(
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a customer operations agent. "
                    "Use the lookup_customer tool when requested."
                ),
            },
            {
                "role": "user",
                "content": (
                    "اطلاعات مشتری با شناسه CUST-1001 را بررسی کن. "
                    "حتماً ابزار lookup_customer را فراخوانی کن."
                ),
            },
        ],
        tools=tools,
        tool_choice="required",
    )

    message = result["choices"][0]["message"]

    print("MODEL:", result.get("model"))
    print("TOOL CALLS:")

    for tool_call in message.get("tool_calls", []):
        print(json.dumps(tool_call, ensure_ascii=False, indent=2))

    if not message.get("tool_calls"):
        raise RuntimeError("Function Calling test failed.")

    print("\nCLOUDFLARE_TESTS_PASSED")


if __name__ == "__main__":
    asyncio.run(main())