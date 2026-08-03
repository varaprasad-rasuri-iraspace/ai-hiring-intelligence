"""Rankings API routes"""

import json
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.ranking import Ranking
from app.models.evaluation import Evaluation
from app.models.candidate import Candidate
from app.models.job import Job
from app.schemas.ranking import (
    RankingResponse,
    RankingListResponse,
    RankJobCandidatesResponse,
    RankingSummaryItem,
)
from app.services.evaluation_service import EvaluationService
from app.services.candidate_service import CandidateService
from app.services.job_service import JobService
from app.services.task_service import TaskService, TaskType
from app.services.queue_service import QueueService, QueueError
from app.schemas.task import TaskEnqueueResponse
from app.scoring.engine import ScoringEngine

router = APIRouter(prefix="/rankings", tags=["rankings"])
logger = logging.getLogger(__name__)
RANKING_QUEUE_KEY = "aihi:tasks:job_rank"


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


async def _run_job_ranking(
    job_id: int,
    db: AsyncSession,
):
    """Recalculate rankings for a job and persist ranking rows."""
    job_service = JobService(db)
    job = await job_service.get_job(job_id)

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    candidate_service = CandidateService(db)
    candidates = await candidate_service.get_candidates_by_job(job_id)

    if not candidates:
        raise HTTPException(status_code=400, detail="No candidates found for this job")

    eval_service = EvaluationService(db)
    scoring_engine = ScoringEngine()

    candidates_with_scores = []
    all_scores = []

    for candidate in candidates:
        evaluation = await eval_service.get_evaluation_by_candidate(candidate.id)
        if evaluation and evaluation.is_complete and evaluation.final_score:
            candidates_with_scores.append(
                {
                    "candidate": candidate,
                    "evaluation": evaluation,
                    "score": evaluation.final_score,
                }
            )
            all_scores.append(evaluation.final_score)

    if not candidates_with_scores:
        raise HTTPException(
            status_code=400,
            detail="No evaluated candidates found. Evaluate candidates first.",
        )

    candidates_with_scores.sort(key=lambda x: x["score"], reverse=True)

    rankings_created = []

    for rank, item in enumerate(candidates_with_scores, 1):
        candidate = item["candidate"]
        evaluation = item["evaluation"]
        score = item["score"]

        percentile = scoring_engine.calculate_percentile(score, all_scores)
        existing = await eval_service.get_ranking_by_candidate(candidate.id)

        if existing:
            existing.rank = rank
            existing.score = score
            existing.percentile = percentile
            rankings_created.append(existing)
        else:
            ranking = await eval_service.create_ranking(
                evaluation_id=evaluation.id,
                job_id=job_id,
                candidate_id=candidate.id,
                rank=rank,
                score=score,
                percentile=percentile,
            )
            rankings_created.append(ranking)

    return RankJobCandidatesResponse(
        message=f"Ranked {len(rankings_created)} candidates",
        rankings=[
            RankingSummaryItem(
                candidate_id=r.candidate_id,
                rank=r.rank or 0,
                score=r.score or 0.0,
                percentile=r.percentile,
            )
            for r in rankings_created
        ],
    )


@router.get("/job/{job_id}", response_model=RankingListResponse)
async def get_job_rankings(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get all candidate rankings for a job.
    
    Returns candidates ranked by their evaluation scores,
    including full evaluation details.
    """
    try:
        # Get job
        job_service = JobService(db)
        job = await job_service.get_job(job_id)
        
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Get rankings
        eval_service = EvaluationService(db)
        rankings = await eval_service.get_rankings_by_job(job_id)
        
        # Build response
        ranking_responses = []
        for ranking in rankings:
            # Get candidate
            candidate_service = CandidateService(db)
            candidate = await candidate_service.get_candidate(ranking.candidate_id)
            
            # Get evaluation
            evaluation = await eval_service.get_evaluation(ranking.evaluation_id)
            
            # Parse evaluation data safely
            strengths = []
            missing_skills = []
            risks = []
            interview_focus = []

            if evaluation:
                strength_data = safe_parse_json(evaluation.strengths, default=[], context=f"evaluation {evaluation.id} strengths")
                if isinstance(strength_data, list):
                    for s in strength_data:
                        if isinstance(s, dict):
                            strengths.append(s.get("description", str(s)))
                        else:
                            strengths.append(str(s))

                missing_skills = safe_parse_json(evaluation.missing_skills, default=[], context=f"evaluation {evaluation.id} missing_skills")
                if not isinstance(missing_skills, list):
                    missing_skills = []

                risk_data = safe_parse_json(evaluation.risks, default=[], context=f"evaluation {evaluation.id} risks")
                if isinstance(risk_data, list):
                    for r in risk_data:
                        if isinstance(r, dict):
                            risks.append(r.get("description", str(r)))
                        else:
                            risks.append(str(r))

                focus_data = safe_parse_json(evaluation.interview_focus, default=[], context=f"evaluation {evaluation.id} interview_focus")
                if isinstance(focus_data, list):
                    for f in focus_data:
                        if isinstance(f, dict):
                            interview_focus.append(f.get("topic", str(f)))
                        else:
                            interview_focus.append(str(f))
            
            ranking_responses.append(RankingResponse(
                rank=ranking.rank or 0,
                candidate_id=ranking.candidate_id,
                candidate_name=candidate.name if candidate else None,
                score=ranking.score or 0.0,
                percentile=ranking.percentile,
                strengths=strengths,
                missing_skills=missing_skills,
                risks=risks,
                interview_focus=interview_focus,
                summary=ranking.summary,
                created_at=ranking.created_at,
            ))
        
        return RankingListResponse(
            job_id=job_id,
            job_title=job.title,
            total_candidates=len(ranking_responses),
            rankings=ranking_responses,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get rankings for job_id=%s: %s", job_id, type(e).__name__)
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch rankings. Please try again.",
        )


@router.post("/job/{job_id}/rank", response_model=TaskEnqueueResponse)
async def rank_job_candidates(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Queue ranking recalculation for a job and return async task id."""
    try:
        task_service = TaskService(db)
        task = await task_service.create_task(
            task_type=TaskType.JOB_RANK,
            payload={"job_id": job_id},
        )
        queue = QueueService()
        try:
            await queue.lpush(RANKING_QUEUE_KEY, str(task.id))
        except QueueError:
            await task_service.set_failed(task, "Queue unavailable.")
            raise HTTPException(status_code=503, detail="Task queue unavailable. Please try again.")

        return TaskEnqueueResponse(
            task_id=task.id,
            status="pending",
            message="Ranking task queued.",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to rank candidates for job_id=%s: %s", job_id, type(e).__name__)
        raise HTTPException(
            status_code=500,
            detail="Failed to queue ranking task. Please try again.",
        )


@router.get("/{candidate_id}")
async def get_candidate_ranking(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get ranking for a specific candidate"""
    try:
        eval_service = EvaluationService(db)
        ranking = await eval_service.get_ranking_by_candidate(candidate_id)
        
        if ranking is None:
            raise HTTPException(status_code=404, detail="Ranking not found")
        
        return RankingResponse(
            rank=ranking.rank or 0,
            candidate_id=ranking.candidate_id,
            score=ranking.score or 0.0,
            percentile=ranking.percentile,
            summary=ranking.summary,
            created_at=ranking.created_at,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get ranking for candidate_id=%s: %s", candidate_id, type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to fetch ranking. Please try again.")
