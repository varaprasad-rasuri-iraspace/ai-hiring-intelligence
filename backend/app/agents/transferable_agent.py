"""Transferable Skills Agent - Identifies skills that can transfer between technologies"""

from pydantic import BaseModel, Field
from app.services.llm_service import LLMService, get_llm_service
from app.prompts.transferable_agent import TRANSFERABLE_AGENT_SYSTEM_PROMPT, TRANSFERABLE_AGENT_USER_PROMPT


class TransferableSkillItem(BaseModel):
    """Individual transferable skill mapping"""
    from_skill: str
    to_skill: str
    transferability_score: float = Field(ge=0, le=1)
    explanation: str


class TransferableSkillsOutput(BaseModel):
    """Output schema for Transferable Skills Agent"""
    skills: list[TransferableSkillItem] = []
    total_transferable: int = 0
    overall_transferability_score: float = Field(ge=0, le=1)


class TransferableSkillsAgent:
    """Agent for identifying transferable and adaptable skills"""
    
    def __init__(self, llm_service: LLMService | None = None):
        self.llm = llm_service or get_llm_service()
    
    async def analyze(
        self,
        candidate_skills: list[str],
        required_skills: list[str],
        missing_skills: list[str],
    ) -> TransferableSkillsOutput:
        """
        Analyze candidate skills to identify transferable ones.
        
        Args:
            candidate_skills: Skills the candidate has
            required_skills: Skills required for the job
            missing_skills: Skills the candidate lacks
            
        Returns:
            TransferableSkillsOutput with transferability analysis
        """
        user_prompt = TRANSFERABLE_AGENT_USER_PROMPT.format(
            required_skills=required_skills,
            candidate_skills=candidate_skills,
            missing_skills=missing_skills,
        )
        
        messages = [{"role": "user", "content": user_prompt}]
        
        try:
            result = await self.llm.chat(
                messages=messages,
                system_prompt=TRANSFERABLE_AGENT_SYSTEM_PROMPT,
                response_format=TransferableSkillsOutput,
            )
            return result
        except Exception as e:
            return TransferableSkillsOutput(
                skills=[],
                total_transferable=0,
                overall_transferability_score=0.0,
            )
    
    def calculate_transferable_score(self, result: TransferableSkillsOutput) -> float:
        """
        Calculate transferable skills score.
        Max is 1.0 (10% of total score).
        
        Args:
            result: Output from transferable skills analysis
            
        Returns:
            Score from 0 to 1.0
        """
        return result.overall_transferability_score
