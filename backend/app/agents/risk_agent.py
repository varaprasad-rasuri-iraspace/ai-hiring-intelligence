"""Risk Analysis Agent - Identifies hiring risks"""

from typing import Any
from pydantic import BaseModel, Field
from app.services.llm_service import LLMService, get_llm_service
from app.prompts.risk_agent import RISK_AGENT_SYSTEM_PROMPT, RISK_AGENT_USER_PROMPT


class RiskItem(BaseModel):
    """Individual hiring risk"""
    risk_type: str
    severity: str
    description: str
    evidence: str | None = None


class RiskAnalysisOutput(BaseModel):
    """Output schema for Risk Analysis Agent"""
    risks: list[RiskItem] = []
    risk_score: float = Field(ge=0, le=100)
    overall_assessment: str = ""
    hiring_recommendation: str = ""  # proceed/caution/reject
    investigation_areas: list[str] = []


class RiskAnalysisAgent:
    """Agent for identifying potential hiring risks"""
    
    def __init__(self, llm_service: LLMService | None = None):
        self.llm = llm_service or get_llm_service()
    
    async def analyze(
        self,
        name: str | None,
        years_experience: int | None,
        experience_details: list[dict[str, Any]],
        skills: list[str],
        certifications: list[str],
        education: list[dict[str, Any]],
    ) -> RiskAnalysisOutput:
        """
        Analyze candidate profile for potential hiring risks.
        
        Args:
            name: Candidate name
            years_experience: Total years of experience
            experience_details: Work experience entries
            skills: List of skills
            certifications: List of certifications
            education: Education entries
            
        Returns:
            RiskAnalysisOutput with identified risks
        """
        # Format experience details
        exp_text = self._format_experience(experience_details)
        
        user_prompt = RISK_AGENT_USER_PROMPT.format(
            name=name or "Unknown",
            years_experience=years_experience or "Not specified",
            experience_details=exp_text,
            skills=skills,
            certifications=certifications,
            education=education,
        )
        
        messages = [{"role": "user", "content": user_prompt}]
        
        try:
            result = await self.llm.chat(
                messages=messages,
                system_prompt=RISK_AGENT_SYSTEM_PROMPT,
                response_format=RiskAnalysisOutput,
            )
            return result
        except Exception as e:
            return RiskAnalysisOutput(
                risks=[],
                risk_score=50.0,  # Neutral on error
                overall_assessment="Unable to assess risks",
                hiring_recommendation="caution",
                investigation_areas=["Verify all claims"],
            )
    
    def _format_experience(
        self,
        experience_details: list[dict[str, Any]],
    ) -> str:
        """Format experience for prompt"""
        if not experience_details:
            return "No experience details provided."
        
        lines = []
        for exp in experience_details[:5]:  # Limit to 5 entries
            company = exp.get("company", "Unknown")
            duration = exp.get("duration", "")
            lines.append(f"- {company} ({duration})")
        
        return "\n".join(lines)
    
    def calculate_risk_penalty(self, result: RiskAnalysisOutput) -> float:
        """
        Calculate risk penalty.
        Lower risk score = better (less penalty).
        Max penalty is -0.5 (5% of total score).
        
        Args:
            result: Output from risk analysis
            
        Returns:
            Penalty from 0 to -0.5
        """
        # Risk score: 0 = no risk, 100 = high risk
        # Convert to penalty: -0.5 max penalty at risk_score = 100
        if result.risk_score <= 30:
            return 0.0  # Low risk, no penalty
        elif result.risk_score >= 70:
            return -0.5  # High risk, max penalty
        else:
            # Linear interpolation between 30 and 70
            normalized = (result.risk_score - 30) / 40
            return -0.5 * normalized
    
    def get_high_severity_risks(self, result: RiskAnalysisOutput) -> list[str]:
        """Extract high severity risk descriptions"""
        return [
            risk.description
            for risk in result.risks
            if risk.severity == "high"
        ]
