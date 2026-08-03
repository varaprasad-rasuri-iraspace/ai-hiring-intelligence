"""Resume Parsing Agent - Extracts candidate information from resumes"""

import logging
from typing import Any
from pydantic import BaseModel
from app.services.llm_service import LLMService, get_llm_service, LLMError
from app.prompts.resume_agent import RESUME_AGENT_SYSTEM_PROMPT, RESUME_AGENT_USER_PROMPT

logger = logging.getLogger(__name__)


class ResumeParsingOutput(BaseModel):
    """Output schema for Resume Parsing Agent"""
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    location: str | None = None
    summary: str | None = None
    skills: list[str] = []
    years_experience: int | None = None
    experience_details: list[dict[str, Any]] = []
    education: list[dict[str, Any]] = []
    certifications: list[str] = []
    projects: list[dict[str, Any]] = []


class ResumeParsingAgent:
    """Agent for extracting structured candidate information from resume text"""
    
    def __init__(self, llm_service: LLMService | None = None):
        self.llm = llm_service or get_llm_service()
    
    async def parse(self, resume_text: str) -> ResumeParsingOutput:
        """
        Parse resume text and extract structured information.
        
        Args:
            resume_text: Raw text extracted from resume file
            
        Returns:
            ResumeParsingOutput with extracted candidate data
        """
        # Check if resume text is valid
        if not resume_text or len(resume_text.strip()) < 10:
            logger.warning(f"Resume text too short or empty: {len(resume_text) if resume_text else 0} chars")
            return ResumeParsingOutput()
        
        user_prompt = RESUME_AGENT_USER_PROMPT.format(
            resume_text=resume_text[:8000]  # Limit text length to avoid token limits
        )
        
        messages = [{"role": "user", "content": user_prompt}]
        
        try:
            logger.info(f"Sending resume to AI parser: {len(resume_text)} chars")
            result = await self.llm.chat(
                messages=messages,
                system_prompt=RESUME_AGENT_SYSTEM_PROMPT,
                response_format=ResumeParsingOutput,
            )
            has_name = result.name is not None and len(result.name) > 0
            has_email = result.email is not None and len(result.email) > 0
            logger.info(f"AI parsing successful: has_name={has_name}, has_email={has_email}, skills_count={len(result.skills)}")
            return result
        except LLMError as e:
            logger.error(f"AI parsing failed with LLMError: {e}")
            return ResumeParsingOutput()
        except Exception as e:
            logger.error(f"AI parsing failed with unexpected error: {type(e).__name__}: {e}")
            return ResumeParsingOutput()
    
    def to_candidate_format(self, parsed: ResumeParsingOutput) -> dict:
        """Convert parsed output to candidate format for database"""
        return {
            "name": parsed.name,
            "email": parsed.email,
            "phone": parsed.phone,
            "skills": parsed.skills,
            "years_experience": parsed.years_experience,
            "experience_details": parsed.experience_details,
            "education": parsed.education,
            "certifications": parsed.certifications,
            "projects": parsed.projects,
        }
