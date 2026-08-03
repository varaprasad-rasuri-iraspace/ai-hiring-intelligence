"""Candidates API routes"""

import json
import logging
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.candidate import Candidate
from app.models.job import Job
from app.models.evaluation import Evaluation
from app.schemas.candidate import CandidateResponse, CandidateWithEvaluation
from app.schemas.evaluation import (
    EvaluationResult,
    SkillsMatchResult,
    TransferableSkillsResult,
    RiskAnalysisResult,
    JustificationResult,
    InterviewGuidanceResult,
)
from app.services.candidate_service import CandidateService
from app.services.job_service import JobService
from app.services.evaluation_service import EvaluationService
from app.services.task_service import TaskService, TaskType
from app.services.queue_service import QueueService, QueueError
from app.schemas.task import TaskEnqueueResponse
from app.agents import (
    SkillsMatchAgent,
    TransferableSkillsAgent,
    ExperienceEvaluationAgent,
    RiskAnalysisAgent,
    JustificationAgent,
    InterviewGuidanceAgent,
)
from app.scoring.engine import ScoringEngine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/candidates", tags=["candidates"])
EVALUATE_QUEUE_KEY = "aihi:tasks:candidate_evaluate"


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


@router.get("/", response_model=list[CandidateResponse])
async def list_all_candidates(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Get all candidates across all jobs"""
    try:
        service = CandidateService(db)
        candidates = await service.get_all_candidates(limit=limit, offset=offset)

        result = []
        for candidate in candidates:
            skills = safe_parse_json(candidate.skills, default=[], context=f"candidate {candidate.id} skills")

            result.append(CandidateResponse(
                id=candidate.id,
                job_id=candidate.job_id,
                name=candidate.name,
                email=candidate.email,
                phone=candidate.phone,
                skills=skills if isinstance(skills, list) else [],
                years_experience=candidate.years_experience,
                is_parsed=candidate.is_parsed,
                parsing_confidence=candidate.parsing_confidence,
                created_at=candidate.created_at,
            ))

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to list candidates: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to list candidates")


@router.get("/job/{job_id}", response_model=list[CandidateResponse])
async def list_candidates_by_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get all candidates for a specific job"""
    try:
        service = CandidateService(db)
        candidates = await service.get_candidates_by_job(job_id)

        result = []
        for candidate in candidates:
            skills = safe_parse_json(candidate.skills, default=[], context=f"candidate {candidate.id} skills")
            
            # Debug logging - safe (no PII values, only boolean presence)
            has_skills_db = candidate.skills is not None and len(candidate.skills) > 10  # JSON array check
            skills_count = len(skills) if isinstance(skills, list) else 0
            logger.info(f"Candidate {candidate.id}: has_name={candidate.name is not None}, has_email={candidate.email is not None}, skills_in_db={has_skills_db}, skills_parsed={skills_count}, is_parsed={candidate.is_parsed}")

            result.append(CandidateResponse(
                id=candidate.id,
                job_id=candidate.job_id,
                name=candidate.name,
                email=candidate.email,
                phone=candidate.phone,
                skills=skills if isinstance(skills, list) else [],
                years_experience=candidate.years_experience,
                is_parsed=candidate.is_parsed,
                parsing_confidence=candidate.parsing_confidence,
                created_at=candidate.created_at,
            ))
        
        logger.info(f"Returning {len(result)} candidates for job_id={job_id}")

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to list candidates for job_id=%s: %s", job_id, type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to list candidates for job")


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific candidate by ID"""
    try:
        service = CandidateService(db)
        candidate = await service.get_candidate(candidate_id)

        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found")

        skills = safe_parse_json(candidate.skills, default=[], context=f"candidate {candidate.id} skills")

        return CandidateResponse(
            id=candidate.id,
            job_id=candidate.job_id,
            name=candidate.name,
            email=candidate.email,
            phone=candidate.phone,
            skills=skills if isinstance(skills, list) else [],
            years_experience=candidate.years_experience,
            is_parsed=candidate.is_parsed,
            parsing_confidence=candidate.parsing_confidence,
            created_at=candidate.created_at,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get candidate candidate_id=%s: %s", candidate_id, type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to get candidate")


async def _run_candidate_evaluation(
    candidate_id: int,
    db: AsyncSession,
):
    """
    Evaluate a candidate against a job.
    
    This runs all AI agents:
    - Skills Match Agent
    - Transferable Skills Agent
    - Experience Evaluation Agent
    - Risk Analysis Agent
    - Justification Agent
    - Interview Guidance Agent
    
    Returns comprehensive evaluation with scoring.
    """
    try:
        degraded_agents: list[str] = []

        # Get candidate and job
        candidate_service = CandidateService(db)
        candidate = await candidate_service.get_candidate(candidate_id)

        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found")

        job_service = JobService(db)
        job = await job_service.get_job(candidate.job_id)

        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")

        if not job.is_analyzed:
            raise HTTPException(
                status_code=400,
                detail="Job must be analyzed before evaluating candidates"
            )

        if not candidate.is_parsed:
            raise HTTPException(
                status_code=400,
                detail="Candidate resume must be parsed before evaluation"
            )

        # Parse job and candidate data safely
        required_skills = safe_parse_json(job.required_skills, default=[], context=f"job {job.id} required_skills")
        optional_skills = safe_parse_json(job.optional_skills, default=[], context=f"job {job.id} optional_skills")
        candidate_skills = safe_parse_json(candidate.skills, default=[], context=f"candidate {candidate.id} skills")
        experience_details = safe_parse_json(candidate.experience_details, default=[], context=f"candidate {candidate.id} experience")
        education = safe_parse_json(candidate.education, default=[], context=f"candidate {candidate.id} education")
        certifications = safe_parse_json(candidate.certifications, default=[], context=f"candidate {candidate.id} certifications")

        # Debug logging - check input data quality
        logger.info(f"Evaluating candidate {candidate_id}: skills_count={len(candidate_skills)}, exp_details_count={len(experience_details)}, years_exp={candidate.years_experience}")
        logger.info(f"Job {job.id} requirements: required_skills={len(required_skills)}, optional_skills={len(optional_skills)}")

        # Run AI agents
        scoring_engine = ScoringEngine()

        try:
            # Skills Match
            skills_agent = SkillsMatchAgent()
            skills_match = await skills_agent.match(
                candidate_skills=candidate_skills,
                required_skills=required_skills,
                optional_skills=optional_skills,
            )
            logger.info(f"Skills match SUCCESS: match_percentage={skills_match.match_percentage}")
        except Exception as e:
            logger.error(f"Skills match FAILED: {type(e).__name__}: {e}")
            degraded_agents.append("skills_match")
            # Create fallback result
            from app.agents.skills_agent import SkillsMatchOutput
            skills_match = SkillsMatchOutput(
                matched_skills=[],
                missing_skills=required_skills,
                match_percentage=0.0,
                match_quality="poor"
            )

        try:
            # Transferable Skills
            transferable_agent = TransferableSkillsAgent()
            transferable = await transferable_agent.analyze(
                candidate_skills=candidate_skills,
                required_skills=required_skills,
                missing_skills=skills_match.missing_skills,
            )
            logger.info(f"Transferable skills SUCCESS: score={transferable.overall_transferability_score}")
        except Exception as e:
            logger.error(f"Transferable skills FAILED: {type(e).__name__}: {e}")
            degraded_agents.append("transferable_skills")
            from app.agents.transferable_agent import TransferableSkillsOutput
            transferable = TransferableSkillsOutput()

        try:
            # Experience Evaluation
            exp_agent = ExperienceEvaluationAgent()
            experience = await exp_agent.evaluate(
                experience_details=experience_details,
                years_experience=candidate.years_experience,
                required_skills=required_skills,
                experience_level=job.experience_level or "Not specified",
                seniority=job.seniority or "Not specified",
            )
            logger.info(f"Experience evaluation SUCCESS: score={experience.experience_score}")
        except Exception as e:
            logger.error(f"Experience evaluation FAILED: {type(e).__name__}: {e}")
            degraded_agents.append("experience_evaluation")
            from app.agents.experience_agent import ExperienceEvaluationOutput, ExperienceAnalysis
            experience = ExperienceEvaluationOutput(
                experience_score=0.0,
                experience_analysis=ExperienceAnalysis(),
                strengths=[],
                concerns=[],
                overall_assessment="Evaluation failed"
            )

        try:
            # Risk Analysis
            risk_agent = RiskAnalysisAgent()
            risks = await risk_agent.analyze(
                name=candidate.name,
                years_experience=candidate.years_experience,
                experience_details=experience_details,
                skills=candidate_skills,
                certifications=certifications,
                education=education,
            )
            logger.info(f"Risk analysis SUCCESS: score={risks.risk_score}")
        except Exception as e:
            logger.error(f"Risk analysis FAILED: {type(e).__name__}: {e}")
            degraded_agents.append("risk_analysis")
            from app.agents.risk_agent import RiskAnalysisOutput
            risks = RiskAnalysisOutput(
                risks=[],
                risk_score=50.0,
                overall_assessment="Risk evaluation failed",
                hiring_recommendation="review"
            )

        # Log AI agent results
        logger.info(f"Agent results summary: skills_match={skills_match.match_percentage}%, exp_score={experience.experience_score}, risk={risks.risk_score}")

        # Calculate scores
        final_score, score_breakdown = scoring_engine.calculate(
            skills_percentage=skills_match.match_percentage,
            experience_score=experience.experience_score,
            project_score=50.0,  # Default, could be enhanced
            transferable_score=transferable.overall_transferability_score,
            domain_match_score=50.0,  # Default, could be enhanced
            risk_score=risks.risk_score,
        )

        logger.info(f"Final score calculated: {final_score}/10, breakdown={score_breakdown}")

        try:
            # Justification
            justification_agent = JustificationAgent()
            justification = await justification_agent.generate(
                job_title=job.title,
                required_skills=required_skills,
                candidate_name=candidate.name,
                skills_match_percentage=skills_match.match_percentage,
                matched_skills=skills_match.matched_skills,
                missing_skills=skills_match.missing_skills,
                experience_score=experience.experience_score,
                strengths=experience.strengths,
                concerns=experience.concerns,
                transferable_skills=[s.model_dump() for s in transferable.skills],
                risk_assessment=risks.overall_assessment,
            )
            logger.info(f"Justification SUCCESS: strengths={len(justification.strengths)}, weaknesses={len(justification.weaknesses)}")
        except Exception as e:
            logger.error(f"Justification FAILED: {type(e).__name__}: {e}")
            degraded_agents.append("justification")
            from app.agents.justification_agent import JustificationOutput
            justification = JustificationOutput(
                strengths=[],
                weaknesses=[],
                reasoning="Justification generation failed",
                summary="Evaluation completed with errors",
                recommendation="review"
            )

        try:
            # Interview Guidance
            interview_agent = InterviewGuidanceAgent()
            interview = await interview_agent.generate(
                job_role=job.role or job.title,
                required_skills=required_skills,
                missing_skills=skills_match.missing_skills,
                risk_areas=risk_agent.get_high_severity_risks(risks),
                concerns=experience.concerns,
                strengths=experience.strengths,
                transferable_skills=[s.model_dump() for s in transferable.skills],
            )
            logger.info(f"Interview guidance SUCCESS: focus_areas={len(interview.focus_areas)}")
        except Exception as e:
            logger.error(f"Interview guidance FAILED: {type(e).__name__}: {e}")
            degraded_agents.append("interview_guidance")
            from app.agents.interview_agent import InterviewGuidanceOutput
            interview = InterviewGuidanceOutput(
                focus_areas=[],
                overall_guidance="Interview guidance generation failed",
                estimated_interview_rounds=3
            )

        # Create evaluation record
        eval_service = EvaluationService(db)
        evaluation = await eval_service.create_evaluation(candidate_id)

        # Build result
        result = EvaluationResult(
            candidate_id=candidate_id,
            job_id=job.id,
            skills_match=SkillsMatchResult(
                matched_skills=skills_match.matched_skills,
                missing_skills=skills_match.missing_skills,
                match_percentage=skills_match.match_percentage,
                match_quality=skills_match.match_quality,
            ),
            transferable_skills=TransferableSkillsResult(
                skills=[s for s in transferable.skills],
                total_transferable=transferable.total_transferable,
                overall_transferability_score=transferable.overall_transferability_score,
            ),
            experience_score=experience.experience_score,
            experience_analysis=experience.overall_assessment,
            risk_analysis=RiskAnalysisResult(
                risks=[r for r in risks.risks],
                risk_score=risks.risk_score,
                overall_assessment=risks.overall_assessment,
                hiring_recommendation=risks.hiring_recommendation,
            ),
            justification=JustificationResult(
                strengths=[s for s in justification.strengths],
                weaknesses=[w for w in justification.weaknesses],
                reasoning=justification.reasoning,
                summary=justification.summary,
                recommendation=justification.recommendation,
            ),
            interview_guidance=InterviewGuidanceResult(
                focus_areas=[f for f in interview.focus_areas],
                overall_guidance=interview.overall_guidance,
                estimated_interview_rounds=interview.estimated_interview_rounds,
            ),
            scores=score_breakdown,
            final_score=final_score,
            ai_degraded=len(degraded_agents) > 0,
            degraded_agents=degraded_agents,
        )

        # Save evaluation
        await eval_service.update_evaluation_from_result(evaluation.id, result)

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Candidate evaluation failed for candidate_id=%s: %s", candidate_id, type(e).__name__)
        raise HTTPException(
            status_code=500,
            detail="Failed to evaluate candidate. Please try again.",
        )


@router.post(
    "/{candidate_id}/evaluate",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=TaskEnqueueResponse,
)
async def evaluate_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Queue candidate evaluation and return async task id."""
    try:
        candidate_service = CandidateService(db)
        candidate = await candidate_service.get_candidate(candidate_id)
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found")

        task_service = TaskService(db)
        task = await task_service.create_task(
            task_type=TaskType.CANDIDATE_EVALUATE,
            payload={"candidate_id": candidate_id},
        )

        queue = QueueService()
        try:
            await queue.lpush(EVALUATE_QUEUE_KEY, str(task.id))
        except QueueError:
            await task_service.set_failed(task, "Queue unavailable.")
            raise HTTPException(status_code=503, detail="Task queue unavailable. Please try again.")

        return TaskEnqueueResponse(
            task_id=task.id,
            status="pending",
            message="Candidate evaluation task queued.",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to queue candidate evaluation for candidate_id=%s: %s", candidate_id, type(e).__name__)
        raise HTTPException(
            status_code=500,
            detail="Failed to queue evaluation task. Please try again.",
        )


@router.delete("/{candidate_id}")
async def delete_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete a candidate by ID"""
    try:
        service = CandidateService(db)
        deleted = await service.delete_candidate(candidate_id)
        
        if not deleted:
            raise HTTPException(status_code=404, detail="Candidate not found")
        
        return {"message": "Candidate deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to delete candidate candidate_id=%s: %s", candidate_id, type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to delete candidate")
