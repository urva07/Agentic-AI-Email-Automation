"""ASGI entry point for the generation API."""

from fastapi import FastAPI

if __package__:
    from .routes.webhook import router as webhook_router
else:
    from routes.webhook import router as webhook_router


app = FastAPI(
    title="Email Automation Generation API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.include_router(webhook_router)