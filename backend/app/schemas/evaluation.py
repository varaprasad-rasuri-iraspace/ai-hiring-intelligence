"""Pydantic schemas for Evaluation-related operations"""

from pydantic import BaseModel, Field


class SkillsMatchResult(BaseModel):
    """Skills match analysis result"""
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    match_percentage: float = Field(ge=0, le=100)
    match_quality: str = Field(description="good/acceptable/poor")


class TransferableSkill(BaseModel):
    """Transferable skill mapping"""
    from_skill: str
    to_skill: str
    transferability_score: float = Field(ge=0, le=1)
    explanation: str


class TransferableSkillsResult(BaseModel):
    """Transferable skills analysis result"""
    skills: list[TransferableSkill] = Field(default_factory=list)
    total_transferable: int = 0
    overall_transferability_score: float = Field(ge=0, le=1)


class RiskItem(BaseModel):
    """Individual hiring risk"""
    risk_type: str = Field(description="Type of risk (tenure/gap/experience/etc)")
    severity: str = Field(description="high/medium/low")
    description: str
    evidence: str | None = None


class RiskAnalysisResult(BaseModel):
    """Risk analysis result"""
    risks: list[RiskItem] = Field(default_factory=list)
    risk_score: float = Field(ge=0, le=100, description="Lower is better")
    overall_assessment: str
    hiring_recommendation: str = Field(description="proceed/caution/reject")


class StrengthWeakness(BaseModel):
    """Strength or weakness item"""
    category: str
    description: str
    evidence: str | None = None


class JustificationResult(BaseModel):
    """Candidate ranking justification"""
    strengths: list[StrengthWeakness] = Field(default_factory=list)
    weaknesses: list[StrengthWeakness] = Field(default_factory=list)
    reasoning: str
    summary: str
    recommendation: str = Field(description="highly_recommend/recommend/neutral/caution/not_recommend")


class InterviewFocusItem(BaseModel):
    """Interview focus area"""
    topic: str
    reason: str
    questions: list[str] = Field(default_factory=list)
    priority: str = Field(description="high/medium/low")


class InterviewGuidanceResult(BaseModel):
    """Interview guidance suggestions"""
    focus_areas: list[InterviewFocusItem] = Field(default_factory=list)
    overall_guidance: str
    estimated_interview_rounds: int = 2


class EvaluationResult(BaseModel):
    """Complete evaluation result"""
    candidate_id: int
    job_id: int
    
    # Skills
    skills_match: SkillsMatchResult
    
    # Transferable Skills
    transferable_skills: TransferableSkillsResult
    
    # Experience
    experience_score: float
    experience_analysis: str
    
    # Risks
    risk_analysis: RiskAnalysisResult
    
    # Justification
    justification: JustificationResult
    
    # Interview
    interview_guidance: InterviewGuidanceResult
    
    # Overall Scoring
    scores: dict = Field(description="Detailed score breakdown")
    final_score: float = Field(ge=0, le=10)

    # Reliability/degraded mode markers
    ai_degraded: bool = False
    degraded_agents: list[str] = Field(default_factory=list)
