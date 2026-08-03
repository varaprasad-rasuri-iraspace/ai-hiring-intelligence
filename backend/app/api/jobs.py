"""Jobs API routes"""

import json
import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.auth.dependencies import CurrentUser
from app.schemas.job import JobCreate, JobResponse, JobAnalyzedResponse, JDAnalysisResult
from app.services.job_service import JobService
from app.services.llm_service import LLMError
from app.agents.jd_agent import JDUnderstandingAgent

router = APIRouter(prefix="/jobs", tags=["jobs"])
logger = logging.getLogger(__name__)


def safe_parse_json(json_str: str | list | dict | None, default: list | dict | None = None, context: str = "") -> list | dict | None:
    """Safely parse JSON string with logging on error. Does not expose sensitive data."""
    if not json_str:
        return default if default is not None else []

    if isinstance(json_str, (list, dict)):
        return json_str

    try:
        result = json.loads(json_str)
        return result
    except json.JSONDecodeError as e:
        if context:
            logger.warning(f"JSON parse error in {context}: {e}")
        else:
            logger.warning(f"JSON parse error: {e}")
        return default if default is not None else []
    except Exception as e:
        logger.error(f"Unexpected JSON parse error: {type(e).__name__}")
        return default if default is not None else []


@router.post("/analyze", response_model=JobAnalyzedResponse)
async def analyze_job(
    job_data: JobCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new job and analyze its description.

    This endpoint:
    1. Creates a job record from the provided data
    2. Analyzes the job description using AI
    3. Extracts structured information (role, skills, experience, etc.)
    4. Updates the job with analyzed data
    """
    service = JobService(db)

    # Create job
    try:
        job = await service.create_job(job_data)
    except Exception as e:
        logger.exception("Failed to create job: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to create job")

    # Analyze with JD Understanding Agent
    agent = JDUnderstandingAgent()
    try:
        analysis = await agent.analyze(job_data.description)
    except Exception as e:
        logger.error(f"AI analysis failed: {str(e)}")
        # Return empty analysis - job is still created
        from app.agents.jd_agent import JDAnalysisOutput
        analysis = JDAnalysisOutput()

    # Update job with analysis
    try:
        job = await service.update_job_analysis(job.id, analysis)
    except Exception as e:
        logger.exception("Failed to update job analysis for job_id=%s: %s", job.id, type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to save job analysis")
    
    # Parse skills from JSON safely
    required_skills = safe_parse_json(job.required_skills, default=[], context=f"job {job.id} required_skills")
    optional_skills = safe_parse_json(job.optional_skills, default=[], context=f"job {job.id} optional_skills")

    # Ensure they are lists
    if not isinstance(required_skills, list):
        required_skills = []
    if not isinstance(optional_skills, list):
        optional_skills = []
    
    return JobAnalyzedResponse(
        job=JobResponse(
            id=job.id,
            title=job.title,
            description=job.description,
            role=job.role,
            required_skills=required_skills,
            optional_skills=optional_skills,
            experience_level=job.experience_level,
            seniority=job.seniority,
            domain=job.domain,
            is_analyzed=job.is_analyzed,
            created_at=job.created_at,
        ),
        analysis=JDAnalysisResult(
            role=analysis.role,
            required_skills=analysis.required_skills,
            optional_skills=analysis.optional_skills,
            experience_level=analysis.experience_level,
            seniority=analysis.seniority,
            domain=analysis.domain,
        ),
    )


@router.get("/", response_model=list[JobResponse])
async def list_jobs(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Get list of all jobs"""
    try:
        service = JobService(db)
        jobs = await service.get_jobs(limit=limit, offset=offset)

        result = []
        for job in jobs:
            required_skills = safe_parse_json(job.required_skills, default=[], context=f"job {job.id} required_skills")
            optional_skills = safe_parse_json(job.optional_skills, default=[], context=f"job {job.id} optional_skills")

            # Ensure they are lists
            if not isinstance(required_skills, list):
                required_skills = []
            if not isinstance(optional_skills, list):
                optional_skills = []

            result.append(JobResponse(
                id=job.id,
                title=job.title,
                description=job.description,
                role=job.role,
                required_skills=required_skills,
                optional_skills=optional_skills,
                experience_level=job.experience_level,
                seniority=job.seniority,
                domain=job.domain,
                is_analyzed=job.is_analyzed,
                created_at=job.created_at,
            ))

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to list jobs: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to list jobs")


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific job by ID"""
    try:
        service = JobService(db)
        job = await service.get_job(job_id)

        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")

        required_skills = safe_parse_json(job.required_skills, default=[], context=f"job {job_id} required_skills")
        optional_skills = safe_parse_json(job.optional_skills, default=[], context=f"job {job_id} optional_skills")

        # Ensure they are lists
        if not isinstance(required_skills, list):
            required_skills = []
        if not isinstance(optional_skills, list):
            optional_skills = []

        return JobResponse(
            id=job.id,
            title=job.title,
            description=job.description,
            role=job.role,
            required_skills=required_skills,
            optional_skills=optional_skills,
            experience_level=job.experience_level,
            seniority=job.seniority,
            domain=job.domain,
            is_analyzed=job.is_analyzed,
            created_at=job.created_at,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get job job_id=%s: %s", job_id, type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to get job")


@router.delete("/{job_id}")
async def delete_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete a job by ID"""
    try:
        service = JobService(db)
        deleted = await service.delete_job(job_id)
        
        if not deleted:
            raise HTTPException(status_code=404, detail="Job not found")
        
        return {"message": "Job deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to delete job job_id=%s: %s", job_id, type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to delete job")
