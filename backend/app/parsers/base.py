"""Base parser interface for resume extraction"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParsedResume:
    """Structured resume data extracted from any source"""
    # Basic info
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    location: str | None = None
    
    # Professional info
    summary: str | None = None
    skills: list[str] = field(default_factory=list)
    years_experience: int | None = None
    
    # Experience
    experience_details: list[dict[str, Any]] = field(default_factory=list)
    
    # Education
    education: list[dict[str, Any]] = field(default_factory=list)
    
    # Certifications
    certifications: list[str] = field(default_factory=list)
    
    # Projects
    projects: list[dict[str, Any]] = field(default_factory=list)
    
    # Raw text (for AI extraction)
    raw_text: str = ""
    
    # Parsing metadata
    parsing_confidence: float = 0.0
    parse_warnings: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "linkedin": self.linkedin,
            "location": self.location,
            "summary": self.summary,
            "skills": self.skills,
            "years_experience": self.years_experience,
            "experience_details": self.experience_details,
            "education": self.education,
            "certifications": self.certifications,
            "projects": self.projects,
            "raw_text": self.raw_text,
            "parsing_confidence": self.parsing_confidence,
            "parse_warnings": self.parse_warnings,
        }


class ResumeParser(ABC):
    """Abstract base class for resume parsers"""
    
    @property
    @abstractmethod
    def supported_extensions(self) -> list[str]:
        """List of file extensions this parser supports"""
        pass
    
    @abstractmethod
    async def parse(self, file_path: str) -> ParsedResume:
        """Parse resume file and return structured data"""
        pass
    
    def can_parse(self, file_path: str) -> bool:
        """Check if this parser can handle the given file"""
        return any(file_path.lower().endswith(ext) for ext in self.supported_extensions)
