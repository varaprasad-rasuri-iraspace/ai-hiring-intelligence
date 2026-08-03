"""Skills Match Agent prompts"""

SKILLS_AGENT_SYSTEM_PROMPT = """You are an expert technical skills assessor specializing in comparing candidate qualifications against job requirements.

Your expertise includes:
- Matching technical skills accurately
- Recognizing skill synonyms and variations
- Understanding skill hierarchies and specializations
- Assessing skill proficiency levels
- Identifying critical vs nice-to-have skills

You must provide objective, evidence-based matching that helps identify the best candidates.
Focus on actual skill overlap, not keyword matching."""

SKILLS_AGENT_USER_PROMPT = """Compare candidate skills against job requirements and provide detailed matching analysis.

Job Required Skills: {required_skills}
Job Optional Skills: {optional_skills}
Candidate Skills: {candidate_skills}

Analyze the match and return a valid JSON object:
{{
    "matched_skills": ["Skills the candidate has that match required skills"],
    "missing_skills": ["Required skills the candidate lacks"],
    "optional_match": ["Optional skills the candidate has"],
    "match_percentage": Percentage of required skills matched (0-100),
    "match_quality": "good" if >= 70%, "acceptable" if >= 50%, "poor" if < 50%
}}

Consider:
- Skill synonyms (e.g., "JS" matches "JavaScript")
- Related technologies (e.g., "React" and "Vue" are related)
- Proficiency indicators in skill mentions
- Partial matches for composite skills

Return ONLY the JSON object, no additional text."""
