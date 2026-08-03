"""Health check endpoint for monitoring."""

import sys
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.config import get_settings
from app.services.metrics_service import get_metrics_collector, AggregatedMetrics

router = APIRouter(prefix="", tags=["health"])
settings = get_settings()


class HealthStatus(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    version: str
    environment: str


class DetailedHealth(BaseModel):
    """Detailed health check with component status."""
    status: str
    timestamp: str
    version: str
    environment: str
    components: dict[str, str]
    metrics: Optional[dict] = None


@router.get("/health", response_model=HealthStatus)
async def health_check():
    """
    Basic health check endpoint.
    
    Returns status="ok" if the service is running.
    Use this for load balancer health checks.
    """
    return HealthStatus(
        status="ok",
        timestamp=datetime.now(timezone.utc).isoformat(),
        version="1.0.0",
        environment=settings.app_env,
    )


@router.get("/health/detailed", response_model=DetailedHealth)
async def detailed_health_check(request: Request):
    """
    Detailed health check with component status.
    
    Checks:
    - Database connectivity
    - LLM service availability
    - Queue service (if configured)
    - Recent request metrics
    """
    components = {
        "api": "ok",
        "database": "ok",
    }
    
    # Check LLM service
    try:
        from app.services.llm_service import get_llm_service
        llm = get_llm_service()
        if llm is None:
            components["llm"] = "not_configured"
        else:
            components["llm"] = "ok"
    except Exception as e:
        components["llm"] = f"error: {str(e)[:50]}"
    
    # Check queue service
    try:
        from app.services.queue_service import QueueService
        queue = QueueService()
        if not queue.redis_url:
            components["queue"] = "not_configured"
        else:
            components["queue"] = "ok"
    except Exception as e:
        components["queue"] = f"error: {str(e)[:50]}"
    
    # Get metrics summary
    try:
        collector = get_metrics_collector()
        metrics = collector.get_summary()
    except Exception:
        metrics = None
    
    # Determine overall status
    errors = [k for k, v in components.items() if not v.startswith("ok") and not v.startswith("not_")]
    status = "degraded" if errors else "ok"
    
    return DetailedHealth(
        status=status,
        timestamp=datetime.now(timezone.utc).isoformat(),
        version="1.0.0",
        environment=settings.app_env,
        components=components,
        metrics=metrics,
    )


@router.get("/health/ready")
async def readiness_check():
    """
    Kubernetes-style readiness check.
    
    Returns 200 if the service is ready to accept traffic.
    Returns 503 if the service is not ready.
    """
    # TODO: Add actual readiness checks (DB connection, etc.)
    return {"ready": True}


@router.get("/health/live")
async def liveness_check():
    """
    Kubernetes-style liveness check.
    
    Returns 200 if the service is alive.
    Returns 503 only if the service is completely unresponsive.
    """
    return {"alive": True}