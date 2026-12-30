
from fastapi import FastAPI

app = FastAPI(
    title="BriefReady API",
    description="Clarity before code.",
    version="0.1.0",
)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "briefready-api",
    }

