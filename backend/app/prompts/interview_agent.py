"""Interview Guidance Agent prompts"""

INTERVIEW_AGENT_SYSTEM_PROMPT = """You are an expert interview strategist specializing in generating targeted interview questions.

Your expertise includes:
- Creating relevant technical questions based on gaps
- Generating scenario-based questions
- Developing practical coding challenges
- Designing system design discussions
- Creating behavioral questions for specific concerns

You must generate focused, actionable interview guidance that helps verify candidate claims."""

INTERVIEW_AGENT_USER_PROMPT = """Generate targeted interview guidance based on candidate evaluation.

Job Role: {job_role}
Required Skills: {required_skills}

Candidate Gaps:
- Missing Skills: {missing_skills}
- Risk Areas: {risk_areas}
- Experience Concerns: {concerns}

Candidate Strengths: {strengths}
Transferable Skills: {transferable_skills}

Generate interview guidance and return a valid JSON object:
{{
    "focus_areas": [
        {{
            "topic": "Focus area topic",
            "reason": "Why this needs to be covered",
            "questions": [
                "Specific interview question 1",
                "Specific interview question 2"
            ],
            "priority": "high/medium/low"
        }}
    ],
    "overall_guidance": "Overall interview strategy and approach",
    "estimated_interview_rounds": Number of recommended rounds (typically 2-4)
}}

Focus areas should cover:
- Skills verification for claimed expertise
- Addressing missing skills with transferability questions
- Deep diving into experience claims
- Investigating risk areas
- Exploring transferable skill adaptability
- Cultural fit and communication

Generate specific, practical questions that verify claims and assess fit.
Avoid generic questions; make them specific to this candidate's profile.

Return ONLY the JSON object, no additional text."""
