"""Interview Guidance Agent - Generates interview questions"""

from typing import Any
from pydantic import BaseModel, Field
from app.services.llm_service import LLMService, get_llm_service
from app.prompts.interview_agent import INTERVIEW_AGENT_SYSTEM_PROMPT, INTERVIEW_AGENT_USER_PROMPT


class InterviewFocusItem(BaseModel):
    """Interview focus area"""
    topic: str
    reason: str
    questions: list[str] = []
    priority: str = "medium"  # high/medium/low


class InterviewGuidanceOutput(BaseModel):
    """Output schema for Interview Guidance Agent"""
    focus_areas: list[InterviewFocusItem] = []
    overall_guidance: str = ""
    estimated_interview_rounds: int = 2


class InterviewGuidanceAgent:
    """Agent for generating interview guidance and questions"""
    
    def __init__(self, llm_service: LLMService | None = None):
        self.llm = llm_service or get_llm_service()
    
    async def generate(
        self,
        job_role: str,
        required_skills: list[str],
        missing_skills: list[str],
        risk_areas: list[str],
        concerns: list[str],
        strengths: list[str],
        transferable_skills: list[dict[str, Any]],
    ) -> InterviewGuidanceOutput:
        """
        Generate targeted interview guidance.
        
        Args:
            job_role: Job role title
            required_skills: Required skills
            missing_skills: Skills candidate lacks
            risk_areas: Identified risk areas
            concerns: Experience concerns
            strengths: Candidate strengths
            transferable_skills: Transferable skills
            
        Returns:
            InterviewGuidanceOutput with guidance
        """
        user_prompt = INTERVIEW_AGENT_USER_PROMPT.format(
            job_role=job_role,
            required_skills=required_skills,
            missing_skills=missing_skills,
            risk_areas=risk_areas,
            concerns=concerns,
            strengths=strengths,
            transferable_skills=transferable_skills,
        )
        
        messages = [{"role": "user", "content": user_prompt}]
        
        try:
            result = await self.llm.chat(
                messages=messages,
                system_prompt=INTERVIEW_AGENT_SYSTEM_PROMPT,
                response_format=InterviewGuidanceOutput,
            )
            return result
        except Exception as e:
            return InterviewGuidanceOutput(
                focus_areas=[],
                overall_guidance="Unable to generate interview guidance",
                estimated_interview_rounds=2,
            )
    
    def get_focus_topics(self, result: InterviewGuidanceOutput) -> list[str]:
        """Extract focus topic names"""
        return [f.topic for f in result.focus_areas]
    
    def get_high_priority_topics(self, result: InterviewGuidanceOutput) -> list[str]:
        """Extract high priority focus topics"""
        return [
            f.topic for f in result.focus_areas
            if f.priority == "high"
        ]
    
    def get_all_questions(self, result: InterviewGuidanceOutput) -> list[str]:
        """Extract all suggested questions"""
        questions = []
        for focus in result.focus_areas:
            questions.extend(focus.questions)
        return questions
