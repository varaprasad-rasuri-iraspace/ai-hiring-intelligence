"""Candidate model for storing candidate information"""

from datetime import datetime
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class Candidate(Base):
    """Candidate model representing a job applicant"""
    
    __tablename__ = "candidates"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    
    # Basic info
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    
    # Parsed resume data
    raw_resume_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)  # JSON array
    years_experience: Mapped[int | None] = mapped_column(Integer, nullable=True)
    experience_details: Mapped[list | dict | None] = mapped_column(JSONB, nullable=True)  # JSON
    education: Mapped[list | dict | None] = mapped_column(JSONB, nullable=True)  # JSON
    certifications: Mapped[list | dict | None] = mapped_column(JSONB, nullable=True)  # JSON
    
    # Parsing status
    is_parsed: Mapped[bool] = mapped_column(default=False)
    parsing_confidence: Mapped[float | None] = mapped_column(default=None)
    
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
    job: Mapped["Job"] = relationship(back_populates="candidates")
    resumes: Mapped[list["Resume"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan"
    )
    evaluations: Mapped[list["Evaluation"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Candidate(id={self.id}, name='{self.name}')>"
