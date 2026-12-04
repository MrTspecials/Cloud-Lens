from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from . import models  # noqa: F401  (registers the tables)
from .database import Base, engine
from .routers import admin, auth, costs


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # creates tables if missing
    yield


app = FastAPI(title="CloudLens", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(costs.router)


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}