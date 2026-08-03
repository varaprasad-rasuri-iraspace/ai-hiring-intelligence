"""Evaluation model for storing AI evaluation results"""

from datetime import datetime
from sqlalchemy import String, Text, Integer, Float, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class Evaluation(Base):
    """Evaluation model for AI-powered candidate evaluation"""
    
    __tablename__ = "evaluations"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    
    # Skills Evaluation
    matched_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # JSON array
    missing_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # JSON array
    transferable_skills: Mapped[dict | list | None] = mapped_column(JSONB, nullable=True)  # JSON
    skills_match_percentage: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    # Experience Evaluation
    experience_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    experience_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    
    # Risk Analysis
    risks: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # JSON array
    risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    # Justification
    strengths: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # JSON array
    weaknesses: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # JSON array
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Interview Guidance
    interview_focus: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # JSON array
    suggested_questions: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # JSON array
    
    # Overall Scores
    skills_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    project_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    domain_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    transferable_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    final_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    # Status
    is_complete: Mapped[bool] = mapped_column(default=False)
    evaluation_error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
    
    # Relationships
    candidate: Mapped["Candidate"] = relationship(back_populates="evaluations")
    ranking: Mapped["Ranking"] = relationship(
        back_populates="evaluation",
        uselist=False
    )
    
    def __repr__(self) -> str:
        return f"<Evaluation(id={self.id}, candidate_id={self.candidate_id})>"
