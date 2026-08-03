"""Candidate Service for candidate-related operations"""
from typing import Sequence
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.schemas.candidate import CandidateCreate
from app.parsers.base import ParsedResume


class CandidateService:
    """Service for candidate-related business logic"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_candidate(self, data: CandidateCreate) -> Candidate:
        """Create a new candidate"""
        candidate = Candidate(
            job_id=data.job_id,
            name=data.name,
            email=data.email,
        )
        
        self.db.add(candidate)
        await self.db.flush()
        await self.db.refresh(candidate)
        
        return candidate
    
    async def get_candidate(self, candidate_id: int) -> Candidate | None:
        """Get a candidate by ID"""
        result = await self.db.execute(
            select(Candidate).where(Candidate.id == candidate_id)
        )
        return result.scalar_one_or_none()
    
    async def get_candidates_by_job(self, job_id: int) -> Sequence[Candidate]:
        """Get all candidates for a job"""
        result = await self.db.execute(
            select(Candidate)
            .where(Candidate.job_id == job_id)
            .order_by(Candidate.created_at.desc())
        )
        return result.scalars().all()

    async def get_all_candidates(self, limit: int = 100, offset: int = 0) -> Sequence[Candidate]:
        """Get all candidates across all jobs"""
        result = await self.db.execute(
            select(Candidate)
            .order_by(Candidate.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()
    
    async def update_candidate_from_parsed(
        self,
        candidate_id: int,
        parsed: ParsedResume,
    ) -> Candidate | None:
        """Update candidate data from parsed resume"""
        candidate = await self.get_candidate(candidate_id)
        
        if candidate is None:
            return None
        
        # Update basic info
        if parsed.name:
            candidate.name = parsed.name
        if parsed.email:
            candidate.email = parsed.email
        if parsed.phone:
            candidate.phone = parsed.phone
        
        # Update parsed data
        candidate.raw_resume_text = parsed.raw_text
        candidate.skills = parsed.skills
        candidate.years_experience = parsed.years_experience
        candidate.experience_details = parsed.experience_details
        candidate.education = parsed.education
        candidate.certifications = parsed.certifications
        candidate.is_parsed = True
        candidate.parsing_confidence = parsed.parsing_confidence
        
        await self.db.flush()
        await self.db.refresh(candidate)
        
        return candidate
    
    async def add_resume(
        self,
        candidate_id: int,
        filename: str,
        original_filename: str,
        file_path: str,
        file_size: int,
        file_type: str,
        storage_backend: str = "local",
    ) -> Resume:
        """Add a resume file to a candidate.

        ``storage_backend`` records where the file lives
        ("supabase" / "s3" / "local"). Defaults to "local" for backward
        compatibility with existing callers and tests.
        """
        resume = Resume(
            candidate_id=candidate_id,
            filename=filename,
            original_filename=original_filename,
            file_path=file_path,
            file_size=file_size,
            file_type=file_type,
            storage_backend=storage_backend,
        )

        self.db.add(resume)
        await self.db.flush()
        await self.db.refresh(resume)

        return resume
    
    async def delete_candidate(self, candidate_id: int) -> bool:
        """Delete a candidate"""
        candidate = await self.get_candidate(candidate_id)
        
        if candidate is None:
            return False
        
        await self.db.delete(candidate)
        return True
