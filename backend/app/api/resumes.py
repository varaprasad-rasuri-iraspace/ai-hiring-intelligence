"""Resumes API routes"""

import os
import re
import uuid
import logging
from sqlalchemy import select
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.candidate import CandidateCreate
from app.schemas.resume import SupportedFormatsResponse, ResumeUploadResponse
from app.services.candidate_service import CandidateService
from app.services.task_service import TaskService, TaskType
from app.services.queue_service import QueueService, QueueError
from app.services.resume_storage_service import ResumeStorageService, StorageError
from app.parsers.factory import get_parser_for_file, get_supported_extensions
from app.agents.resume_agent import ResumeParsingAgent
from app.config import get_settings
from app.models.resume import Resume

settings = get_settings()
router = APIRouter(prefix="/resumes", tags=["resumes"])
logger = logging.getLogger(__name__)
RESUME_PARSE_QUEUE_KEY = "aihi:tasks:resume_parse"

# Ensure upload directory exists
os.makedirs(settings.upload_dir, exist_ok=True)


async def _run_resume_parsing(candidate_id: int, db: AsyncSession) -> dict:
    """Parse a candidate resume file and persist parsed candidate data."""
    candidate_service = CandidateService(db)
    candidate = await candidate_service.get_candidate(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    result = await db.execute(
        select(Resume)
        .where(Resume.candidate_id == candidate_id)
        .order_by(Resume.created_at.desc())
    )
    resume = result.scalar_one_or_none()
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")

    storage = ResumeStorageService()
    file_path = resume.file_path
    temp_path = file_path
    temp_created = False

    try:
        temp_path, temp_created = await storage.materialize_resume(file_path)
    except StorageError:
        resume.parse_error = "Resume file not found."
        await db.flush()
        raise HTTPException(status_code=404, detail="Resume file not found")

    try:
        parser = get_parser_for_file(temp_path)
        parsed_resume = None

        if parser:
            parsed_resume = await parser.parse(temp_path)
            fp_has_name = parsed_resume.name is not None and len(parsed_resume.name) > 0 if parsed_resume else False
            fp_has_email = parsed_resume.email is not None and len(parsed_resume.email) > 0 if parsed_resume else False
            logger.info("File parser result: has_name=%s, has_email=%s", fp_has_name, fp_has_email)
        else:
            logger.warning("No parser found for file type: %s", resume.file_type)

        logger.info("Processing resume parsing task: candidate_id=%s, resume_id=%s", candidate_id, resume.id)

        filename_base = resume.original_filename.rsplit(".", 1)[0]
        fallback_name = re.sub(r"[_\-]+", " ", filename_base).strip()
        logger.info("Filename fallback prepared: base_len=%s, cleaned_len=%s", len(filename_base), len(fallback_name))

        ai_parsed = None

        if parsed_resume and parsed_resume.raw_text:
            agent = ResumeParsingAgent()
            ai_parsed = await agent.parse(parsed_resume.raw_text)

            ai_has_name = ai_parsed.name is not None and len(ai_parsed.name) > 0
            ai_has_email = ai_parsed.email is not None and len(ai_parsed.email) > 0
            logger.info(
                "AI parsing result: has_name=%s, has_email=%s, skills_count=%s",
                ai_has_name,
                ai_has_email,
                len(ai_parsed.skills) if ai_parsed.skills else 0,
            )

            if ai_parsed.name:
                candidate.name = ai_parsed.name
                parsed_resume.name = ai_parsed.name
            elif parsed_resume.name:
                candidate.name = parsed_resume.name
            elif fallback_name and len(fallback_name) > 1:
                candidate.name = fallback_name.title()
                parsed_resume.name = fallback_name.title()

            if ai_parsed.email:
                candidate.email = ai_parsed.email
                parsed_resume.email = ai_parsed.email
            elif parsed_resume.email:
                candidate.email = parsed_resume.email

            if ai_parsed.phone:
                candidate.phone = ai_parsed.phone
                parsed_resume.phone = ai_parsed.phone
            elif parsed_resume.phone:
                candidate.phone = parsed_resume.phone

            if ai_parsed.skills:
                parsed_resume.skills = ai_parsed.skills
            if ai_parsed.years_experience:
                parsed_resume.years_experience = ai_parsed.years_experience
            if ai_parsed.experience_details:
                parsed_resume.experience_details = ai_parsed.experience_details
            if ai_parsed.education:
                parsed_resume.education = ai_parsed.education
            if ai_parsed.certifications:
                parsed_resume.certifications = ai_parsed.certifications
            if ai_parsed.projects:
                parsed_resume.projects = ai_parsed.projects
        else:
            logger.warning("No parsed resume or raw text available for candidate_id=%s", candidate_id)
            if not candidate.name and fallback_name and len(fallback_name) > 1:
                candidate.name = fallback_name.title()

        if parsed_resume:
            await candidate_service.update_candidate_from_parsed(candidate.id, parsed_resume)

        if candidate.name is None and fallback_name and len(fallback_name) > 1:
            candidate.name = fallback_name.title()
            await db.flush()

        resume.is_parsed = True
        resume.parse_error = None
        await db.flush()
        await db.refresh(candidate)

        final_has_name = candidate.name is not None and len(candidate.name) > 0
        final_has_email = candidate.email is not None and len(candidate.email) > 0
        logger.info(
            "Final candidate result: id=%s, has_name=%s, has_email=%s, is_parsed=%s",
            candidate.id,
            final_has_name,
            final_has_email,
            candidate.is_parsed,
        )

        return {
            "candidate_id": candidate.id,
            "resume_id": resume.id,
            "status": "completed",
            "message": "Resume parsing completed.",
        }
    finally:
        if temp_created and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                logger.warning("Failed to clean up temporary resume file: %s", temp_path)


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_resume(
    job_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a resume file and queue async parsing.

    Supports PDF, DOCX formats.
    1. Saves the uploaded file
    2. Creates the candidate and resume records
    3. Enqueues a background parsing task
    """
    # Validate filename presence first to avoid internal parsing errors.
    if not file.filename or not file.filename.strip():
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    supported = get_supported_extensions()
    file_ext = os.path.splitext(file.filename)[1].lower()

    if file_ext not in supported:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported: {supported}"
        )

    unique_id = str(uuid.uuid4())
    safe_filename = f"{unique_id}{file_ext}"
    storage = ResumeStorageService()
    storage_ref = None
    candidate = None
    resume = None

    try:
        content = await file.read()

        if len(content) > settings.max_file_size_bytes:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Max size: {settings.max_file_size_mb}MB"
            )

        storage_ref = await storage.store_resume(content, safe_filename, file.content_type)

        candidate_service = CandidateService(db)
        candidate = await candidate_service.create_candidate(CandidateCreate(job_id=job_id))

        resume = await candidate_service.add_resume(
            candidate_id=candidate.id,
            filename=safe_filename,
            original_filename=file.filename,
            file_path=storage_ref,
            file_size=len(content),
            file_type=file_ext[1:],  # Remove leading dot
            storage_backend=storage.storage_backend,
        )
        logger.info(
            "Resume stored: candidate_id=%s, resume_id=%s, storage_backend=%s",
            candidate.id,
            resume.id,
            storage.storage_backend,
        )

        task_service = TaskService(db)
        task = await task_service.create_task(
            task_type=TaskType.RESUME_PARSE,
            payload={"candidate_id": candidate.id, "resume_id": resume.id},
        )

        queue = QueueService()
        try:
            await queue.lpush(RESUME_PARSE_QUEUE_KEY, str(task.id))
        except QueueError:
            await task_service.set_failed(task, "Queue unavailable.")
            raise HTTPException(status_code=503, detail="Task queue unavailable. Please try again.")

        return ResumeUploadResponse(
            candidate_id=candidate.id,
            task_id=task.id,
            status="pending",
            message="Resume parsing task queued.",
        )

    except HTTPException:
        if storage_ref and resume is None:
            await storage.delete(storage_ref)
        raise
    except Exception as e:
        logger.exception("Resume upload failed for job_id=%s: %s", job_id, type(e).__name__)
        if storage_ref and resume is None:
            await storage.delete(storage_ref)
        raise HTTPException(
            status_code=500,
            detail="Failed to process resume. Please try again.",
        )


@router.get("/supported-formats", response_model=SupportedFormatsResponse)
async def get_supported_formats():
    """Get list of supported resume file formats"""
    return SupportedFormatsResponse(
        supported_formats=get_supported_extensions(),
        max_file_size_mb=settings.max_file_size_mb,
    )
