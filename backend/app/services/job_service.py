"""Job Service for job-related operations"""

from typing import Sequence
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.job import Job
from app.schemas.job import JobCreate, JDAnalysisResult


class JobService:
    """Service for job-related business logic"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_job(self, job_data: JobCreate) -> Job:
        """Create a new job"""
        job = Job(
            title=job_data.title,
            description=job_data.description,
        )
        
        self.db.add(job)
        await self.db.flush()
        await self.db.refresh(job)
        
        return job
    
    async def get_job(self, job_id: int) -> Job | None:
        """Get a job by ID"""
        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )
        return result.scalar_one_or_none()
    
    async def get_jobs(self, limit: int = 100, offset: int = 0) -> Sequence[Job]:
        """Get list of jobs"""
        result = await self.db.execute(
            select(Job)
            .order_by(Job.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()
    
    async def update_job_analysis(
        self,
        job_id: int,
        analysis: JDAnalysisResult,
    ) -> Job | None:
        """Update a job with analyzed data"""
        job = await self.get_job(job_id)
        
        if job is None:
            return None
        
        job.role = analysis.role
        job.required_skills = analysis.required_skills
        job.optional_skills = analysis.optional_skills
        job.experience_level = analysis.experience_level
        job.seniority = analysis.seniority
        job.domain = analysis.domain
        job.is_analyzed = True
        
        await self.db.flush()
        await self.db.refresh(job)
        
        return job
    
    async def delete_job(self, job_id: int) -> bool:
        """Delete a job"""
        job = await self.get_job(job_id)
        
        if job is None:
            return False
        
        await self.db.delete(job)
        return True
