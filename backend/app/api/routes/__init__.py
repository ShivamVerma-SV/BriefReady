from fastapi import APIRouter

from app.api.routes import analysis, consent, health, projects, session, settings

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(session.router)
api_v1_router.include_router(analysis.router)
api_v1_router.include_router(projects.router)
api_v1_router.include_router(settings.router)
api_v1_router.include_router(consent.router)
