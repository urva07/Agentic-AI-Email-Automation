"""Run the generation API server."""

from app import app
from config import settings
import uvicorn


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=settings.service.host,
        port=settings.service.port,
    )
