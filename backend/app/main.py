"""Hustler Loans API entry point."""

from fastapi import FastAPI

from app.config import get_settings
from app.pricing.routes import router as pricing_router

settings = get_settings()
app = FastAPI(title="Hustler Loans API", version="0.1.0")
app.include_router(pricing_router, prefix=settings.api_prefix)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
