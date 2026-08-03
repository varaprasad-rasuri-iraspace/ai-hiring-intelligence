"""PDF resume parser using pdfplumber"""

import re
import logging
import pdfplumber
from pathlib import Path
from app.parsers.base import ResumeParser, ParsedResume

logger = logging.getLogger(__name__)


class PDFParser(ResumeParser):
    """Parser for PDF resume files using pdfplumber"""
    
    @property
    def supported_extensions(self) -> list[str]:
        return [".pdf"]
    
    async def parse(self, file_path: str) -> ParsedResume:
        """Extract text and structured data from PDF resume"""
        
        parsed = ParsedResume()
        
        try:
            logger.info(f"Parsing PDF: {file_path}")
            with pdfplumber.open(file_path) as pdf:
                text_parts = []
                
                for page in pdf.pages:
                    text = page.extract_text()
                    if text and text.strip():
                        text_parts.append(text)
                
                # Combine all text
                raw_text = "\n\n".join(text_parts)
                parsed.raw_text = raw_text
                logger.info(f"PDF parsed: {len(raw_text)} chars extracted, {len(text_parts)} pages")
                
                # Extract structured information
                self._extract_contact_info(parsed, raw_text)
                self._extract_skills(parsed, raw_text)
                self._extract_experience(parsed, raw_text)
                self._extract_education(parsed, raw_text)
                self._extract_certifications(parsed, raw_text)
                self._extract_projects(parsed, raw_text)
                
                # Calculate confidence based on extraction success
                parsed.parsing_confidence = self._calculate_confidence(parsed)
                
        except Exception as e:
            parsed.parse_warnings.append(f"PDF parsing error: {str(e)}")
            parsed.parsing_confidence = 0.0
        
        return parsed
    
    def _extract_contact_info(self, parsed: ParsedResume, text: str) -> None:
        """Extract contact information from text"""
        lines = text.strip().split("\n")
        
        # Email extraction
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            parsed.email = emails[0]
        
        # Phone extraction
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        phones = re.findall(phone_pattern, text)
        for phone in phones:
            if len(re.sub(r'\D', '', phone)) >= 10:
                parsed.phone = phone
                break
        
        # LinkedIn extraction
        linkedin_pattern = r'linkedin\.com/in/[A-Za-z0-9-]+'
        linkedin = re.findall(linkedin_pattern, text, re.IGNORECASE)
        if linkedin:
            parsed.linkedin = f"https://{linkedin[0]}"
        
        # Name extraction (usually first non-empty line)
        for line in lines[:10]:  # Check more lines
            line = line.strip()
            # Skip if it looks like a header, email, phone, or contains special chars
            if line and len(line) < 60 and not re.search(r'[@:#\d]', line):
                # Skip common non-name headers
                skip_words = ['resume', 'cv', 'curriculum', 'vitae', 'profile', 'summary', 
                             'experience', 'education', 'skills', 'contact', 'objective',
                             'personal', 'professional', 'work', 'projects', 'certifications']
                lower_line = line.lower()
                if any(skip in lower_line for skip in skip_words):
                    continue
                
                # Check if it looks like a name (1-5 words, letters/hyphens/apostrophes allowed)
                words = line.split()
                if 1 <= len(words) <= 5:
                    # Allow letters, hyphens, apostrophes (for names like O'Connor, Anne-Marie, José)
                    if all(re.match(r"^[A-Za-zÀ-ÿ]+([\-'\.][A-Za-zÀ-ÿ]+)*$", w) for w in words):
                        if not parsed.name:
                            parsed.name = line
                            break
    
    def _extract_skills(self, parsed: ParsedResume, text: str) -> None:
        """Extract skills from text"""
        # Common skills keywords
        skill_keywords = [
            # Programming languages
            "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust",
            "Ruby", "PHP", "Swift", "Kotlin", "Scala", "R", "MATLAB",
            # Web technologies
            "HTML", "CSS", "React", "Angular", "Vue", "Node.js", "Express",
            "Django", "Flask", "Spring", "ASP.NET", "Next.js", "Svelte",
            # Databases
            "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch",
            "DynamoDB", "Cassandra", "Oracle", "SQLite",
            # Cloud & DevOps
            "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform",
            "Jenkins", "GitLab CI", "GitHub Actions", "Linux",
            # Data & ML
            "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
            "Pandas", "NumPy", "Scikit-learn", "NLP", "Computer Vision",
            # Other
            "Git", "REST", "GraphQL", "Microservices", "Agile", "Scrum",
        ]
        
        found_skills = []
        text_lower = text.lower()
        
        for skill in skill_keywords:
            if skill.lower() in text_lower:
                found_skills.append(skill)
        
        parsed.skills = found_skills
    
    def _extract_experience(self, parsed: ParsedResume, text: str) -> None:
        """Extract work experience entries"""
        # Simple extraction - look for date patterns
        date_pattern = r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s*\d{4}\s*[-–]\s*(Present|\d{4})'
        
        experience_entries = []
        lines = text.split("\n")
        current_entry = None
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Check for date pattern indicating new experience entry
            if re.search(date_pattern, line, re.IGNORECASE):
                if current_entry:
                    experience_entries.append(current_entry)
                
                current_entry = {
                    "company": line,
                    "details": [],
                    "duration": re.search(date_pattern, line, re.IGNORECASE).group()
                }
            elif current_entry and line and len(line) < 200:
                current_entry["details"].append(line)
        
        if current_entry:
            experience_entries.append(current_entry)
        
        parsed.experience_details = experience_entries
        
        # Estimate years of experience
        parsed.years_experience = self._estimate_years(text)
    
    def _extract_education(self, parsed: ParsedResume, text: str) -> None:
        """Extract education entries"""
        degree_keywords = [
            "Bachelor", "Master", "PhD", "Ph.D", "B.S.", "M.S.", "B.A.", "M.A.",
            "BSc", "MSc", "MBA", "Associate", "Diploma",
        ]
        
        universities = [
            "University", "College", "Institute", "School", "Academy",
        ]
        
        education_entries = []
        lines = text.split("\n")
        
        for line in lines:
            line = line.strip()
            line_upper = line.upper()
            
            # Check if line contains degree and university indicators
            has_degree = any(keyword.upper() in line_upper for keyword in degree_keywords)
            has_university = any(uni.upper() in line_upper for uni in universities)
            
            if has_degree or has_university:
                entry = {
                    "text": line,
                    "degree": None,
                    "institution": None,
                    "year": None,
                }
                
                # Extract year
                year_match = re.search(r'\b(19|20)\d{2}\b', line)
                if year_match:
                    entry["year"] = year_match.group()
                
                education_entries.append(entry)
        
        parsed.education = education_entries[:5]  # Limit to 5 entries
    
    def _extract_certifications(self, parsed: ParsedResume, text: str) -> None:
        """Extract certifications"""
        cert_keywords = [
            "AWS Certified", "Azure Certified", "Google Cloud", "CCNA", "CCNP",
            "PMP", "CISSP", "CISM", "Oracle Certified", "Microsoft Certified",
            "Scrum Master", "Certified", "Professional",
        ]
        
        certifications = []
        
        for keyword in cert_keywords:
            if keyword.lower() in text.lower():
                # Extract the line containing the certification
                lines = text.split("\n")
                for line in lines:
                    if keyword.lower() in line.lower():
                        certifications.append(line.strip())
                        break
        
        parsed.certifications = certifications
    
    def _extract_projects(self, parsed: ParsedResume, text: str) -> None:
        """Extract project information"""
        project_keywords = [
            "Project", "Built", "Developed", "Created", "Implemented",
            "Designed", "Launched",
        ]
        
        project_entries = []
        lines = text.split("\n")
        
        for line in lines:
            line = line.strip()
            line_upper = line.upper()
            
            # Check if line starts with project-related keywords
            for keyword in project_keywords:
                if line_upper.startswith(keyword.upper()) or line_upper.startswith(f"• {keyword.upper()}") or line_upper.startswith(f"- {keyword.upper()}"):
                    if len(line) > 10 and len(line) < 300:
                        project_entries.append({
                            "name": line,
                            "description": line,
                        })
                    break
        
        parsed.projects = project_entries[:10]  # Limit to 10 projects
    
    def _estimate_years(self, text: str) -> int | None:
        """Estimate total years of experience from text"""
        # Look for patterns like "X years" or "X+ years"
        patterns = [
            r'(\d+)\+?\s*years?\s*(?:of)?\s*experience',
            r'(\d+)\+?\s*years?\s*(?:in|of)',
        ]
        
        max_years = 0
        text_lower = text.lower()
        
        for pattern in patterns:
            matches = re.findall(pattern, text_lower)
            for match in matches:
                years = int(match)
                if years > max_years and years < 50:
                    max_years = years
        
        return max_years if max_years > 0 else None
    
    def _calculate_confidence(self, parsed: ParsedResume) -> float:
        """Calculate parsing confidence score"""
        score = 0.0
        
        # Base score if we have raw text
        if parsed.raw_text:
            score += 0.3
        
        # Points for extracted fields
        if parsed.name:
            score += 0.1
        if parsed.email:
            score += 0.1
        if parsed.phone:
            score += 0.05
        if parsed.skills:
            score += 0.15
            # Bonus for more skills
            score += min(len(parsed.skills) * 0.01, 0.1)
        if parsed.years_experience:
            score += 0.1
        if parsed.experience_details:
            score += 0.1
        if parsed.education:
            score += 0.1
        
        return min(score, 1.0)
