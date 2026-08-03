"""AI Hiring Intelligence System - FastAPI Application"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import close_db
from app.api import auth_router, jobs_router, resumes_router, candidates_router, rankings_router, tasks_router, metrics_router, prompts_router
from app.api import health_router
from app.middleware import RequestIDMiddleware

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    import logging
    import warnings

    logger = logging.getLogger(__name__)

    if not settings.database_url or settings.database_url == "postgresql://user:password@localhost/db":
        warnings.warn("DATABASE_URL is not properly configured! Check Render environment variables.")

    if not settings.minimax_api_key or settings.minimax_api_key == "your_minimax_api_key_here":
        logger.error("MiniMax API key is not configured. AI resume parsing and job analysis will not work.")
        logger.error("Set MINIMAX_API_KEY in your Render dashboard environment variables.")
    else:
        logger.info("MiniMax API key is configured")
        try:
            from app.services.llm_service import get_llm_service

            llm = get_llm_service()
            if llm.client:
                test_response = await llm.chat_with_prompt("Say 'OK'", None)
                logger.info("LLM connectivity test successful: %s", test_response[:20])
            else:
                logger.warning("LLM client not initialized; skipping connectivity test")
        except Exception as e:
            logger.error("LLM connectivity test failed: %s: %s", type(e).__name__, e)
            logger.error("This may be due to provider configuration, network restrictions, or rate limiting.")

    yield
    await close_db()


app = FastAPI(
    title="AI Hiring Intelligence System",
    description="""
    An AI-powered recruitment assistant for intelligent candidate evaluation.

    Features:
    - Job description analysis and understanding
    - Resume parsing and extraction
    - Multi-agent candidate evaluation
    - Explainable ranking with justifications
    - Transferable skills detection
    - Hiring risk analysis
    - Interview guidance generation
    """,
    version="0.1.0",
    lifespan=lifespan,
)

# Add request ID middleware first (before CORS)
app.add_middleware(RequestIDMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(jobs_router)
app.include_router(resumes_router)
app.include_router(candidates_router)
app.include_router(rankings_router)
app.include_router(tasks_router)
app.include_router(metrics_router)
app.include_router(prompts_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "AI Hiring Intelligence System",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    health_status = {
        "status": "healthy",
        "database": "connected",
        "llm": "unknown",
    }

    try:
        from app.services.llm_service import get_llm_service

        llm = get_llm_service()
        if llm.client:
            await llm.chat_with_prompt("Test", None)
            health_status["llm"] = "connected"
        else:
            health_status["llm"] = "not_configured"
    except Exception as e:
        health_status["llm"] = f"error: {type(e).__name__}"
        health_status["status"] = "degraded"

    return health_status


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug,
    )
