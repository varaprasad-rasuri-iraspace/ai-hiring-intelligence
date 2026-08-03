"""Resume model for storing uploaded resume files"""

from datetime import datetime
from sqlalchemy import String, Integer, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class Resume(Base):
    """Resume model representing uploaded resume files"""
    
    __tablename__ = "resumes"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    
    # File info
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_type: Mapped[str] = mapped_column(String(50), nullable=False)  # pdf, docx, txt

    # Storage backend (Phase 4): "supabase" / "s3" / "local"
    # - "supabase"  -> Supabase Storage via S3-compatible API
    # - "s3"        -> any other S3-compatible bucket
    # - "local"     -> local disk under upload_dir (Render ephemeral disk - dev only)
    storage_backend: Mapped[str] = mapped_column(String(20), nullable=False, server_default="local")
    
    # Parsing status
    is_parsed: Mapped[bool] = mapped_column(default=False)
    parse_error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    
    # Relationships
    candidate: Mapped["Candidate"] = relationship(back_populates="resumes")
    
    def __repr__(self) -> str:
        return f"<Resume(id={self.id}, filename='{self.filename}')>"
