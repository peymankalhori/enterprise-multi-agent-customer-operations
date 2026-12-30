from fastapi import APIRouter

from app.database.health import check_database

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    database = await check_database()

    healthy = database["status"] == "healthy"

    return {
        "status": "healthy" if healthy else "degraded",
        "services": {
            "api": "healthy",
            "database": database,
        },
    }