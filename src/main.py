from fastapi import FastAPI

from src.routes.health import router as health_router
from src.routes.welcome import router as welcome_router

app = FastAPI(
    title="Google Maps Scraper API",
    version="0.1.0",
)

app.include_router(welcome_router)
app.include_router(health_router)
