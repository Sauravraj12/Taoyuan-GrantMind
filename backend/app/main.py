from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.core.config import get_settings
from app.database import Base, engine


settings = get_settings()
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Taoyuan GrantMind API",
    description="Intelligent matching engine for Taoyuan youth startup grants and government tenders.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
