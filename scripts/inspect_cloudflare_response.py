import asyncio
import json

from app.providers.cloudflare import CloudflareProvider


async def main():
    provider = CloudflareProvider()

    response = await provider.chat(
        messages=[
            {
                "role": "system",
                "content": "Answer briefly in Persian.",
            },
            {
                "role": "user",
                "content": "در یک جمله توضیح بده بازپرداخت چیست.",
            },
        ]
    )

    choice = response["choices"][0]
    message = choice["message"]

    print("=== RESPONSE METADATA ===")
    print("FINISH REASON:", choice.get("finish_reason"))
    print("MESSAGE KEYS:", list(message.keys()))
    print("CONTENT:", repr(message.get("content")))
    print("REASONING:", repr(message.get("reasoning")))
    print("REASONING CONTENT:", repr(message.get("reasoning_content")))
    print("USAGE:", json.dumps(
        response.get("usage", {}),
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    asyncio.run(main())