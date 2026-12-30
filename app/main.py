import asyncio
import sys
from contextlib import asynccontextmanager

# Psycopg async connections require SelectorEventLoop on Windows.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from sqlalchemy.engine import make_url

from app.api.routes import approvals, customers, health, workflows
from app.core.config import settings
from app.database.session import close_database
from app.graph.builder import build_graph


def get_checkpoint_database_url() -> str:
    database_url = make_url(settings.database_url)
    psycopg_url = database_url.set(drivername="postgresql")
    return psycopg_url.render_as_string(hide_password=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        checkpoint_url = get_checkpoint_database_url()

        async with AsyncPostgresSaver.from_conn_string(
            checkpoint_url
        ) as checkpointer:
            await checkpointer.setup()

            app.state.checkpointer = checkpointer
            app.state.graph = build_graph(
                checkpointer=checkpointer
            )

            yield

    finally:
        await close_database()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Enterprise Multi-Agent Customer Operations API",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(customers.router)
app.include_router(workflows.router)
app.include_router(approvals.router)


@app.get("/")
async def root():
    return {
        "application": settings.app_name,
        "status": "running",
    }