import asyncio
import json

from app.database.session import AsyncSessionLocal
from app.tools.customer_tools import lookup_customer
from app.tools.dispatcher import execute_tool


async def main():
    print("\n=== CUSTOMER TOOL TEST ===")

    async with AsyncSessionLocal() as db:
        customer = await lookup_customer(
            db=db,
            customer_code="CUST-1001",
        )

        print(
            "CUSTOMER:",
            json.dumps(customer, ensure_ascii=False, indent=2),
        )

        assert customer["found"] is True

        customer_id = customer["customer"]["id"]

        print("\n=== ORDERS TOOL TEST ===")

        orders = await execute_tool(
            "lookup_orders",
            json.dumps({"customer_id": customer_id}),
            db,
        )

        print(json.dumps(orders, ensure_ascii=False, indent=2))

        print("\n=== PAYMENTS TOOL TEST ===")

        payments = await execute_tool(
            "lookup_payments",
            json.dumps({"customer_id": customer_id}),
            db,
        )

        print(json.dumps(payments, ensure_ascii=False, indent=2))

        print("\n=== TICKETS TOOL TEST ===")

        tickets = await execute_tool(
            "lookup_tickets",
            json.dumps({"customer_id": customer_id}),
            db,
        )

        print(json.dumps(tickets, ensure_ascii=False, indent=2))

        print("\n=== SECURITY TEST ===")

        blocked = await execute_tool(
            "delete_customer",
            "{}",
            db,
        )

        print(blocked)

        assert "error" in blocked

    print("\nCUSTOMER_TOOLS_TESTS_PASSED")


if __name__ == "__main__":
    asyncio.run(main())