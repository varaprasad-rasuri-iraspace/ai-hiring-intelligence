"""Evaluation Service for AI evaluation operations"""
from typing import Sequence
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.evaluation import Evaluation
from app.models.ranking import Ranking
from app.models.candidate import Candidate
from app.models.job import Job
from app.schemas.evaluation import EvaluationResult


class EvaluationService:
    """Service for evaluation-related business logic"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_evaluation(
        self,
        candidate_id: int,
    ) -> Evaluation:
        """Create a new evaluation"""
        evaluation = Evaluation(
            candidate_id=candidate_id,
        )
        
        self.db.add(evaluation)
        await self.db.flush()
        await self.db.refresh(evaluation)
        
        return evaluation
    
    async def get_evaluation(self, evaluation_id: int) -> Evaluation | None:
        """Get an evaluation by ID"""
        result = await self.db.execute(
            select(Evaluation).where(Evaluation.id == evaluation_id)
        )
        return result.scalar_one_or_none()
    
    async def get_evaluation_by_candidate(
        self,
        candidate_id: int,
    ) -> Evaluation | None:
        """Get evaluation for a candidate"""
        result = await self.db.execute(
            select(Evaluation)
            .where(Evaluation.candidate_id == candidate_id)
            .order_by(Evaluation.created_at.desc())
            .limit(1)  # Get only the latest evaluation
        )
        return result.scalar_one_or_none()
    
    async def update_evaluation_from_result(
        self,
        evaluation_id: int,
        result: EvaluationResult,
    ) -> Evaluation | None:
        """Update evaluation from evaluation result"""
        evaluation = await self.get_evaluation(evaluation_id)
        
        if evaluation is None:
            return None
        
        # Skills
        evaluation.matched_skills = result.skills_match.matched_skills
        evaluation.missing_skills = result.skills_match.missing_skills
        evaluation.skills_match_percentage = result.skills_match.match_percentage
        
        # Transferable skills
        evaluation.transferable_skills = result.transferable_skills.model_dump()
        
        # Experience
        evaluation.experience_score = result.experience_score
        evaluation.experience_analysis = result.experience_analysis
        
        # Risks
        evaluation.risks = [risk.model_dump() for risk in result.risk_analysis.risks]
        evaluation.risk_score = result.risk_analysis.risk_score
        
        # Justification
        evaluation.strengths = [strength.model_dump() for strength in result.justification.strengths]
        evaluation.weaknesses = [weakness.model_dump() for weakness in result.justification.weaknesses]
        evaluation.reasoning = result.justification.reasoning
        evaluation.recommendation = result.justification.recommendation
        
        # Interview guidance
        evaluation.interview_focus = [area.model_dump() for area in result.interview_guidance.focus_areas]
        evaluation.suggested_questions = [
            question
            for area in result.interview_guidance.focus_areas
            for question in area.questions
        ]
        
        # Scores
        evaluation.skills_score = result.scores.get("skills")
        evaluation.project_score = result.scores.get("project")
        evaluation.domain_score = result.scores.get("domain")
        evaluation.transferable_score = result.scores.get("transferable")
        evaluation.final_score = result.final_score
        
        evaluation.is_complete = True
        
        await self.db.flush()
        await self.db.refresh(evaluation)
        
        return evaluation
    
    async def create_ranking(
        self,
        evaluation_id: int,
        job_id: int,
        candidate_id: int,
        rank: int,
        score: float,
        percentile: float | None = None,
        summary: str | None = None,
    ) -> Ranking:
        """Create a ranking for a candidate"""
        ranking = Ranking(
            evaluation_id=evaluation_id,
            job_id=job_id,
            candidate_id=candidate_id,
            rank=rank,
            score=score,
            percentile=percentile,
            summary=summary,
        )
        
        self.db.add(ranking)
        await self.db.flush()
        await self.db.refresh(ranking)
        
        return ranking
    
    async def get_rankings_by_job(self, job_id: int) -> Sequence[Ranking]:
        """Get all rankings for a job"""
        result = await self.db.execute(
            select(Ranking)
            .where(Ranking.job_id == job_id)
            .order_by(Ranking.rank)
        )
        return result.scalars().all()
    
    async def get_ranking_by_candidate(
        self,
        candidate_id: int,
    ) -> Ranking | None:
        """Get ranking for a candidate"""
        result = await self.db.execute(
            select(Ranking)
            .where(Ranking.candidate_id == candidate_id)
            .order_by(Ranking.created_at.desc())
        )
        return result.scalar_one_or_none()
