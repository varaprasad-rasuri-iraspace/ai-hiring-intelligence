"""Experience Evaluation Agent - Evaluates candidate work experience"""

import logging
from typing import Any
from pydantic import BaseModel
from app.services.llm_service import LLMService, get_llm_service
from app.prompts.experience_agent import EXPERIENCE_AGENT_SYSTEM_PROMPT, EXPERIENCE_AGENT_USER_PROMPT

logger = logging.getLogger(__name__)


class ExperienceAnalysis(BaseModel):
    """Detailed experience analysis breakdown"""
    production_experience: str = ""
    relevant_experience: str = ""
    career_progression: str = ""
    technical_depth: str = ""
    scope_and_impact: str = ""
    ownership_signals: str = ""
    scaling_experience: str = ""


class ExperienceEvaluationOutput(BaseModel):
    """Output schema for Experience Evaluation Agent"""
    experience_score: float = 0.0
    experience_analysis: ExperienceAnalysis
    strengths: list[str] = []
    concerns: list[str] = []
    overall_assessment: str = ""


class ExperienceEvaluationAgent:
    """Agent for evaluating candidate work experience"""
    
    def __init__(self, llm_service: LLMService | None = None):
        self.llm = llm_service or get_llm_service()
    
    async def evaluate(
        self,
        experience_details: list[dict[str, Any]],
        years_experience: int | None,
        required_skills: list[str],
        experience_level: str,
        seniority: str,
    ) -> ExperienceEvaluationOutput:
        """
        Evaluate candidate experience against job requirements.
        
        Args:
            experience_details: List of work experience entries
            years_experience: Total years of experience
            required_skills: Required skills for the job
            experience_level: Required experience level
            seniority: Seniority level required
            
        Returns:
            ExperienceEvaluationOutput with evaluation
        """
        # Format experience details for prompt
        exp_text = self._format_experience_details(experience_details)
        
        user_prompt = EXPERIENCE_AGENT_USER_PROMPT.format(
            experience_level=experience_level,
            required_skills=required_skills,
            seniority=seniority,
            experience_details=exp_text,
            years_experience=years_experience or "Not specified",
        )
        
        messages = [{"role": "user", "content": user_prompt}]
        
        logger.info(f"Evaluating experience: years={years_experience}, exp_entries={len(experience_details)}")
        
        try:
            result = await self.llm.chat(
                messages=messages,
                system_prompt=EXPERIENCE_AGENT_SYSTEM_PROMPT,
                response_format=ExperienceEvaluationOutput,
            )
            logger.info(f"Experience evaluation successful: score={result.experience_score}")
            return result
        except Exception as e:
            logger.error(f"Experience evaluation failed: {type(e).__name__}: {e}")
            return ExperienceEvaluationOutput(
                experience_score=0.0,
                experience_analysis=ExperienceAnalysis(),
                strengths=[],
                concerns=["Error evaluating experience"],
                overall_assessment="Unable to evaluate",
            )
    
    def _format_experience_details(
        self,
        experience_details: list[dict[str, Any]],
    ) -> str:
        """Format experience details for prompt"""
        if not experience_details:
            return "No experience details provided."
        
        lines = []
        for exp in experience_details:
            company = exp.get("company", "Unknown Company")
            title = exp.get("title", "Unknown Title")
            duration = exp.get("duration", "Unknown Duration")
            details = exp.get("details", [])
            
            lines.append(f"- {company} | {title} | {duration}")
            if details:
                for detail in details[:3]:  # Limit details
                    lines.append(f"  • {detail}")
        
        return "\n".join(lines)
    
    def calculate_experience_score(self, result: ExperienceEvaluationOutput) -> float:
        """
        Calculate experience score.
        Score is out of 10, weighted by experience score percentage.
        
        Args:
            result: Output from experience evaluation
            
        Returns:
            Score from 0 to 2.5 (25% of total score)
        """
        # 25% weight of total score, so max is 2.5 points
        base_score = (result.experience_score / 100) * 2.5
        return min(base_score, 2.5)
