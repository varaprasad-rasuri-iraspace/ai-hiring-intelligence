"""JD Understanding Agent - Analyzes job descriptions"""

import json
from pydantic import BaseModel
from app.services.llm_service import LLMService, get_llm_service
from app.prompts.jd_agent import JD_AGENT_SYSTEM_PROMPT, JD_AGENT_USER_PROMPT


class JDAnalysisOutput(BaseModel):
    """Output schema for JD Understanding Agent"""
    role: str | None = None
    required_skills: list[str] = []
    optional_skills: list[str] = []
    experience_level: str | None = None
    seniority: str | None = None
    domain: str | None = None


class JDUnderstandingAgent:
    """Agent for analyzing and understanding job descriptions"""
    
    def __init__(self, llm_service: LLMService | None = None):
        self.llm = llm_service or get_llm_service()
    
    async def analyze(self, job_description: str) -> JDAnalysisOutput:
        """
        Analyze a job description and extract structured information.
        
        Args:
            job_description: Raw text of the job description
            
        Returns:
            JDAnalysisOutput with extracted data
        """
        user_prompt = JD_AGENT_USER_PROMPT.format(
            job_description=job_description
        )
        
        messages = [{"role": "user", "content": user_prompt}]
        
        try:
            result = await self.llm.chat(
                messages=messages,
                system_prompt=JD_AGENT_SYSTEM_PROMPT,
                response_format=JDAnalysisOutput,
            )
            return result
        except Exception as e:
            # Return empty result on error
            return JDAnalysisOutput(
                required_skills=[],
                optional_skills=[],
            )
    
    def format_for_db(self, analysis: JDAnalysisOutput) -> dict:
        """Format analysis output for database storage"""
        return {
            "role": analysis.role,
            "required_skills": json.dumps(analysis.required_skills),
            "optional_skills": json.dumps(analysis.optional_skills),
            "experience_level": analysis.experience_level,
            "seniority": analysis.seniority,
            "domain": analysis.domain,
        }
