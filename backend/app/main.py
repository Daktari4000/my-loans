"""Hustler Loans API entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.lending_routes import create_lending_router
from app.pricing.routes import router as pricing_router
from app.routes.security import router as security_router


def create_app(*, borrower_context=None, staff_context=None, application_context=None, transaction_factory=None):
    settings = get_settings()
    application = FastAPI(
        title="Hustler Loans API",
        version="0.1.0",
        docs_url="/docs" if settings.app_env != "production" else None,
        redoc_url=None,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "Accept", "Idempotency-Key"],
    )
    application.include_router(pricing_router, prefix=settings.api_prefix)
    application.include_router(security_router, prefix=settings.api_prefix)

    if (borrower_context is None) != (staff_context is None):
        raise ValueError("Both lending context dependencies are required")
    if borrower_context is not None:
        options = {}
        if transaction_factory is not None:
            options["transaction_factory"] = transaction_factory
        if application_context is not None:
            options["application_context"] = application_context
        application.include_router(create_lending_router(
            borrower_context=borrower_context, staff_context=staff_context, **options
        ), prefix=settings.api_prefix)
    else:
        from app.security.lending_bridge import (
            application_lending_context,
            borrower_lending_context,
            staff_lending_context,
            payment_lending_context,
            staff_payment_read_context,
            staff_finance_context,
            staff_offer_context,
            staff_review_context,
            staff_support_context,
        )
        application.include_router(create_lending_router(
            borrower_context=borrower_lending_context,
            staff_context=staff_lending_context,
            application_context=application_lending_context,
            staff_review=staff_review_context,
            staff_offer=staff_offer_context,
            staff_support=staff_support_context,
            payment_context=payment_lending_context,
            staff_finance=staff_finance_context,
            staff_payment_read=staff_payment_read_context,
        ), prefix=settings.api_prefix)

    @application.get("/health", tags=["health"])
    def health():
        return {"status": "ok"}

    return application


app = create_app()
