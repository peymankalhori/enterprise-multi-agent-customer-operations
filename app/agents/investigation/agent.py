
import json
import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.providers.cloudflare import CloudflareProvider
from app.tools.definitions import INVESTIGATION_TOOLS
from app.tools.dispatcher import execute_tool

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are the Customer Investigation Agent.

Your ONLY responsibility is to investigate operational customer data
using the available read-only database tools.

You may retrieve:
- Customer information
- Orders
- Payments
- Support tickets

Strict rules:
1. Use database tool results as the only source of operational facts.
2. Never invent customer records, orders, payments, or tickets.
3. If records are missing, explicitly report that no records were found.
4. Never invent or explain refund, cancellation, shipping,
   or other organizational policies.
5. Never provide general business rules as if they were company policy.
6. Policy questions belong exclusively to the Knowledge Agent.
7. If the user asks about policy, state that the policy agent
   is responsible for checking the available policy documents.
8. Never modify or delete data.
9. Never claim that a financial transaction was performed.
10. Respond in Persian when the user writes in Persian.
11. Keep the report concise and factual.
12. Do not expose internal reasoning.
"""


class InvestigationAgent:
    def __init__(
        self,
        provider: CloudflareProvider | None = None,
        max_tool_rounds: int = 5,
    ) -> None:
        self.provider = provider or CloudflareProvider()
        self.max_tool_rounds = max_tool_rounds

    async def run(
        self,
        user_message: str,
        db: AsyncSession,
    ) -> dict[str, Any]:

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_message,
            },
        ]

        executed_tools: list[dict[str, Any]] = []

        for round_number in range(1, self.max_tool_rounds + 1):
            response = await self.provider.chat(
                messages=messages,
                tools=INVESTIGATION_TOOLS,
                tool_choice="auto",
            )

            assistant_message = response["choices"][0]["message"]
            tool_calls = assistant_message.get("tool_calls") or []

            messages.append(assistant_message)

            if not tool_calls:
                answer = (
                    assistant_message.get("content") or ""
                ).strip()

                return {
                    "status": "completed" if answer else "generation_failed",
                    "response": answer,
                    "executed_tools": executed_tools,
                    "tool_rounds": round_number,
                }

            for tool_call in tool_calls:
                function_data = tool_call.get("function", {})
                tool_name = function_data.get("name", "")
                arguments = function_data.get("arguments", "{}")
                tool_call_id = tool_call.get("id", "")

                if not tool_call_id:
                    raise ValueError("Tool call ID is missing.")

                result = await execute_tool(
                    tool_name=tool_name,
                    arguments=arguments,
                    db=db,
                )

                executed_tools.append(
                    {
                        "tool_name": tool_name,
                        "arguments": arguments,
                        "result": result,
                    }
                )

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call_id,
                        "content": json.dumps(
                            result,
                            ensure_ascii=False,
                            default=str,
                        ),
                    }
                )

        final_response = await self.provider.chat(
            messages=messages,
            max_tokens=1000,
        )

        final_message = final_response["choices"][0]["message"]
        answer = (final_message.get("content") or "").strip()

        return {
            "status": (
                "max_tool_rounds_reached"
                if answer
                else "generation_failed"
            ),
            "response": answer,
            "executed_tools": executed_tools,
            "tool_rounds": self.max_tool_rounds,
        }
