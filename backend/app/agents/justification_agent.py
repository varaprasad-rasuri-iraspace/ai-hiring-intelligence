"""Justification Agent - Generates ranking explanations"""

from typing import Any
from pydantic import BaseModel, Field
from app.services.llm_service import LLMService, get_llm_service
from app.prompts.justification_agent import JUSTIFICATION_AGENT_SYSTEM_PROMPT, JUSTIFICATION_AGENT_USER_PROMPT


class StrengthItem(BaseModel):
    """Strength item"""
    category: str
    description: str
    evidence: str | None = None


class WeaknessItem(BaseModel):
    """Weakness item"""
    category: str
    description: str
    evidence: str | None = None


class JustificationOutput(BaseModel):
    """Output schema for Justification Agent"""
    strengths: list[StrengthItem] = []
    weaknesses: list[WeaknessItem] = []
    reasoning: str = ""
    summary: str = ""
    recommendation: str = ""  # highly_recommend/recommend/neutral/caution/not_recommend


class JustificationAgent:
    """Agent for explaining candidate rankings"""
    
    def __init__(self, llm_service: LLMService | None = None):
        self.llm = llm_service or get_llm_service()
    
    async def generate(
        self,
        job_title: str,
        required_skills: list[str],
        candidate_name: str | None,
        skills_match_percentage: float,
        matched_skills: list[str],
        missing_skills: list[str],
        experience_score: float,
        strengths: list[str],
        concerns: list[str],
        transferable_skills: list[dict[str, Any]],
        risk_assessment: str,
    ) -> JustificationOutput:
        """
        Generate comprehensive ranking justification.
        
        Args:
            job_title: Job title
            required_skills: Required skills
            candidate_name: Candidate name
            skills_match_percentage: Skills match percentage
            matched_skills: List of matched skills
            missing_skills: List of missing skills
            experience_score: Experience score
            strengths: Experience strengths
            concerns: Experience concerns
            transferable_skills: Transferable skills list
            risk_assessment: Risk assessment summary
            evaluation: Complete evaluation result
            
        Returns:
            JustificationOutput with explanation
        """
        user_prompt = JUSTIFICATION_AGENT_USER_PROMPT.format(
            job_title=job_title,
            required_skills=required_skills,
            candidate_name=candidate_name or "Candidate",
            skills_match_percentage=skills_match_percentage,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            experience_score=experience_score,
            strengths=strengths,
            concerns=concerns,
            transferable_skills=transferable_skills,
            risk_assessment=risk_assessment,
        )
        
        messages = [{"role": "user", "content": user_prompt}]
        
        try:
            result = await self.llm.chat(
                messages=messages,
                system_prompt=JUSTIFICATION_AGENT_SYSTEM_PROMPT,
                response_format=JustificationOutput,
            )
            return result
        except Exception as e:
            return JustificationOutput(
                strengths=[],
                weaknesses=[],
                reasoning="Unable to generate justification",
                summary="Evaluation could not be completed",
                recommendation="neutral",
            )
    
    def get_strength_descriptions(self, result: JustificationOutput) -> list[str]:
        """Extract strength descriptions"""
        return [s.description for s in result.strengths]
    
    def get_weakness_descriptions(self, result: JustificationOutput) -> list[str]:
        """Extract weakness descriptions"""
        return [w.description for w in result.weaknesses]
