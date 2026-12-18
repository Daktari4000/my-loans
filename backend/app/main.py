"""Hustler Loans API entry point."""

from fastapi import FastAPI

from app.config import get_settings
from app.lending_routes import create_lending_router
from app.pricing.routes import router as pricing_router


def create_app(*, borrower_context=None, staff_context=None, transaction_factory=None):
    settings = get_settings()
    application = FastAPI(title="Hustler Loans API", version="0.1.0")
    application.include_router(pricing_router, prefix=settings.api_prefix)

    if (borrower_context is None) != (staff_context is None):
        raise ValueError("Both lending context dependencies are required")
    if borrower_context is not None:
        options = {}
        if transaction_factory is not None:
            options["transaction_factory"] = transaction_factory
        application.include_router(create_lending_router(
            borrower_context=borrower_context, staff_context=staff_context, **options
        ), prefix=settings.api_prefix)

    @application.get("/health", tags=["health"])
    def health():
        return {"status": "ok"}

    return application


app = create_app()
