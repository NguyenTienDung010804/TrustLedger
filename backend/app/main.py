from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .db import Base, engine, SessionLocal, ensure_schema
from . import models  # noqa
from .seed import seed
from .routers import auth, hkd, bank


@asynccontextmanager
async def lifespan(app):
    ensure_schema()
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="TrustLedger v2", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"], allow_credentials=True)


for r in (auth.router, hkd.router, bank.router):
    app.include_router(r, prefix="/api/v1")
