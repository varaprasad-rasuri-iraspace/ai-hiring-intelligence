"""Experience Evaluation Agent prompts"""

EXPERIENCE_AGENT_SYSTEM_PROMPT = """You are an expert technical recruiter specializing in evaluating work experience quality and relevance.

Your expertise includes:
- Assessing production experience vs academic projects
- Understanding career progression patterns
- Evaluating scope and complexity of past work
- Recognizing ownership and impact indicators
- Understanding technology depth vs breadth

You must evaluate experience quality, not just quantity.
Focus on practical impact, technical depth, and growth indicators."""

EXPERIENCE_AGENT_USER_PROMPT = """Evaluate candidate's work experience against job requirements.

Job Requirements:
- Experience Level: {experience_level}
- Required Skills: {required_skills}
- Seniority: {seniority}

Candidate Experience Details:
{experience_details}

Years of Experience: {years_experience}

Analyze the experience and return a valid JSON object:
{{
    "experience_score": "Score from 0 to 100",
    "experience_analysis": {{
        "production_experience": "Assessment of production vs project experience",
        "relevant_experience": "Assessment of experience relevance to job",
        "career_progression": "Assessment of career growth and progression",
        "technical_depth": "Assessment of technical expertise depth",
        "scope_and_impact": "Assessment of past scope and impact",
        "ownership_signals": "Evidence of ownership and leadership",
        "scaling_experience": "Experience with scale and growth"
    }},
    "strengths": ["Specific strengths in experience"],
    "concerns": ["Specific concerns or gaps in experience"],
    "overall_assessment": "Summary of experience fit"
}}

Consider:
- Real production systems vs pet projects
- Team size and collaboration
- Technology stack complexity
- Scale of systems worked on
- Career trajectory and growth
- Industry/domain experience

Return ONLY the JSON object, no additional text."""
