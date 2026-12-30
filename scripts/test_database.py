import asyncio

from app.database.health import check_database
from app.database.session import AsyncSessionLocal


async def main():
    print("\n=== POSTGRESQL CONNECTION TEST ===")

    result = await check_database()
    print(result)

    if result["status"] != "healthy":
        raise RuntimeError("Database connection failed.")

    print("\n=== ASYNC SESSION TEST ===")

    async with AsyncSessionLocal() as session:
        from sqlalchemy import text

        result = await session.execute(text("SELECT current_database()"))
        database_name = result.scalar_one()

    print("DATABASE:", database_name)
    print("\nDATABASE_TESTS_PASSED")


if __name__ == "__main__":
    asyncio.run(main())