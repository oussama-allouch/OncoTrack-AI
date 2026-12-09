from fastapi import FastAPI

from app.api.health import router as health_router

app = FastAPI(
    title="OncoTrack AI",
    description="API for the OncoTrack AI academic research prototype.",
    version="0.1.0",
)
app.include_router(health_router, prefix="/api/v1")
