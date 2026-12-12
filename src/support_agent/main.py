from contextlib import asynccontextmanager

from fastapi import FastAPI

from support_agent.config import settings
from support_agent.database_service import DBService
from support_agent.routers import health, triage


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = DBService(settings.dsn)
    db.connect()
    app.state.db = db
    try:
        yield
    finally:
        db.close()


app = FastAPI(title="Support agent", lifespan=lifespan)
app.include_router(triage.router)
app.include_router(health.router)
