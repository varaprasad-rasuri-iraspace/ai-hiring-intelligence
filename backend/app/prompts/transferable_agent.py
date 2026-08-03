"""Transferable Skills Agent prompts"""

TRANSFERABLE_AGENT_SYSTEM_PROMPT = """You are an expert in technology skills transferability and learning patterns.

Your expertise includes:
- Understanding how skills transfer between technologies
- Recognizing learning curves and adaptation potential
- Identifying adjacent skill relationships
- Assessing candidate adaptability indicators
- Understanding that strong programmers can learn new technologies

You must identify potential in candidates, not just current state.
Focus on skills that demonstrate adaptability and learning capacity."""

TRANSFERABLE_AGENT_USER_PROMPT = """Analyze candidate skills to identify transferable and adaptable skills that could substitute for missing job requirements.

Required Skills: {required_skills}
Candidate Skills: {candidate_skills}
Missing Skills: {missing_skills}

Identify transferable skills and return a valid JSON object:
{{
    "skills": [
        {{
            "from_skill": "Skill the candidate has",
            "to_skill": "Skill that could transfer from it",
            "transferability_score": 0.0 to 1.0,
            "explanation": "Brief explanation of why this skill transfers"
        }}
    ],
    "total_transferable": "Number of transferable skill mappings found",
    "overall_transferability_score": "Overall score from 0.0 to 1.0"
}}

Consider:
- Similar programming paradigms (OOP, functional)
- Related frameworks/libraries
- Similar toolchains and methodologies
- Problem-solving abilities that transfer
- Strong fundamental skills that apply broadly

Examples:
- Vue.js → React (component-based UI, similar concepts)
- MySQL → PostgreSQL (both SQL, similar syntax)
- Angular → React (component architecture)
- Python → Java (both strongly typed, similar OOP)

Return ONLY the JSON object, no additional text."""
