"""Skills Match Agent - Compares candidate skills with job requirements"""

import logging
from pydantic import BaseModel, Field
from app.services.llm_service import LLMService, get_llm_service
from app.prompts.skills_agent import SKILLS_AGENT_SYSTEM_PROMPT, SKILLS_AGENT_USER_PROMPT

logger = logging.getLogger(__name__)


class SkillsMatchOutput(BaseModel):
    """Output schema for Skills Match Agent"""
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    optional_match: list[str] = []
    match_percentage: float = Field(ge=0, le=100)
    match_quality: str = ""


class SkillsMatchAgent:
    """Agent for comparing candidate skills against job requirements"""
    
    def __init__(self, llm_service: LLMService | None = None):
        self.llm = llm_service or get_llm_service()
    
    async def match(
        self,
        candidate_skills: list[str],
        required_skills: list[str],
        optional_skills: list[str] | None = None,
    ) -> SkillsMatchOutput:
        """
        Match candidate skills against job requirements.
        
        Args:
            candidate_skills: List of skills the candidate has
            required_skills: List of required skills for the job
            optional_skills: List of optional/nice-to-have skills
            
        Returns:
            SkillsMatchOutput with match analysis
        """
        if optional_skills is None:
            optional_skills = []
        
        user_prompt = SKILLS_AGENT_USER_PROMPT.format(
            required_skills=required_skills,
            optional_skills=optional_skills,
            candidate_skills=candidate_skills,
        )
        
        messages = [{"role": "user", "content": user_prompt}]
        
        logger.info(f"Matching skills: candidate_skills={len(candidate_skills)}, required_skills={len(required_skills)}")
        
        try:
            result = await self.llm.chat(
                messages=messages,
                system_prompt=SKILLS_AGENT_SYSTEM_PROMPT,
                response_format=SkillsMatchOutput,
            )
            logger.info(f"Skills match successful: match_percentage={result.match_percentage}, matched={len(result.matched_skills)}")
            return result
        except Exception as e:
            logger.error(f"Skills match failed: {type(e).__name__}: {e}")
            # Return empty result on error
            return SkillsMatchOutput(
                matched_skills=[],
                missing_skills=required_skills,
                match_percentage=0.0,
                match_quality="poor",
            )
    
    def calculate_skill_score(self, match_result: SkillsMatchOutput) -> float:
        """
        Calculate skill score from match result.
        Score is out of 10, weighted by match percentage.
        
        Args:
            match_result: Output from skills match analysis
            
        Returns:
            Score from 0 to 10
        """
        # 35% weight of total score, so max is 3.5 points
        base_score = (match_result.match_percentage / 100) * 3.5
        return min(base_score, 3.5)
