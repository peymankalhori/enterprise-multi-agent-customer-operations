import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.tools.customer_tools import (
    lookup_customer,
    lookup_orders,
    lookup_payments,
    lookup_tickets,
)


async def execute_tool(
    tool_name: str,
    arguments: str,
    db: AsyncSession,
) -> dict:
    try:
        args = json.loads(arguments)
    except json.JSONDecodeError:
        return {"error": "Invalid tool arguments JSON."}

    if not isinstance(args, dict):
        return {"error": "Tool arguments must be a JSON object."}

    allowed_tools = {
        "lookup_customer": (
            lookup_customer,
            {"customer_code"},
        ),
        "lookup_orders": (
            lookup_orders,
            {"customer_id"},
        ),
        "lookup_payments": (
            lookup_payments,
            {"customer_id"},
        ),
        "lookup_tickets": (
            lookup_tickets,
            {"customer_id"},
        ),
    }

    tool = allowed_tools.get(tool_name)

    if tool is None:
        return {"error": f"Tool not allowed: {tool_name}"}

    function, required_keys = tool

    if set(args.keys()) != required_keys:
        return {
            "error": "Invalid tool arguments.",
            "expected_keys": sorted(required_keys),
        }

    try:
        return await function(db=db, **args)

    except Exception:
        return {
            "error": "Tool execution failed.",
            "tool_name": tool_name,
        }
