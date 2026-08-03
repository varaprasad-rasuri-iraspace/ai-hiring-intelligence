"""API routes package"""

from app.api.auth import router as auth_router
from app.api.jobs import router as jobs_router
from app.api.resumes import router as resumes_router
from app.api.candidates import router as candidates_router
from app.api.rankings import router as rankings_router
from app.api.tasks import router as tasks_router
from app.api.metrics import router as metrics_router
from app.api.prompts import router as prompts_router
from app.api.health import router as health_router

__all__ = [
    "auth_router",
    "jobs_router",
    "resumes_router",
    "candidates_router",
    "rankings_router",
    "tasks_router",
    "metrics_router",
    "prompts_router",
    "health_router",
]
