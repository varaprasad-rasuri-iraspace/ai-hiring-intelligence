"""Pydantic schemas package"""

from app.schemas.job import (
    JobCreate,
    JobResponse,
    JobAnalyzedResponse,
    JDAnalysisResult,
)
from app.schemas.candidate import (
    CandidateCreate,
    CandidateResponse,
    CandidateWithEvaluation,
)
from app.schemas.evaluation import (
    EvaluationResult,
    SkillsMatchResult,
    TransferableSkillsResult,
    RiskAnalysisResult,
    JustificationResult,
    InterviewGuidanceResult,
)
from app.schemas.ranking import (
    RankingResponse,
    RankingListResponse,
    RankJobCandidatesResponse,
    RankingSummaryItem,
)
from app.schemas.resume import SupportedFormatsResponse

__all__ = [
    "JobCreate",
    "JobResponse",
    "JobAnalyzedResponse",
    "JDAnalysisResult",
    "CandidateCreate",
    "CandidateResponse",
    "CandidateWithEvaluation",
    "EvaluationResult",
    "SkillsMatchResult",
    "TransferableSkillsResult",
    "RiskAnalysisResult",
    "JustificationResult",
    "InterviewGuidanceResult",
    "RankingResponse",
    "RankingListResponse",
    "RankJobCandidatesResponse",
    "RankingSummaryItem",
    "SupportedFormatsResponse",
]
