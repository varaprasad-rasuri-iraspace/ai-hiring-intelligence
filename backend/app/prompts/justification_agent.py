"""Justification Agent prompts"""

JUSTIFICATION_AGENT_SYSTEM_PROMPT = """You are an expert hiring advisor specializing in explaining candidate evaluations in clear, actionable terms.

Your expertise includes:
- Explaining evaluation reasoning clearly
- Identifying key strengths and differentiators
- Explaining why candidates are ranked as they are
- Providing balanced, objective assessments
- Offering actionable recommendations

You must provide clear, honest explanations that help hiring decisions.
Focus on specific evidence, not vague impressions."""

JUSTIFICATION_AGENT_USER_PROMPT = """Generate a comprehensive justification for this candidate's ranking.

Job: {job_title}
Role Requirements: {required_skills}

Candidate: {candidate_name}
Skills Match: {skills_match_percentage}%
Matched Skills: {matched_skills}
Missing Skills: {missing_skills}
Experience Score: {experience_score}
Strengths: {strengths}
Concerns: {concerns}
Transferable Skills: {transferable_skills}
Risk Assessment: {risk_assessment}

Generate justification and return a valid JSON object:
{{
    "strengths": [
        {{
            "category": "Category (skills/experience/transferable/other)",
            "description": "Specific strength description",
            "evidence": "Evidence from resume supporting this strength"
        }}
    ],
    "weaknesses": [
        {{
            "category": "Category (skills/gaps/experience/risk/other)",
            "description": "Specific weakness description",
            "evidence": "Evidence supporting this weakness"
        }}
    ],
    "reasoning": "Detailed explanation of why this candidate ranked as they did",
    "summary": "2-3 sentence summary of candidate fit",
    "recommendation": "highly_recommend/recommend/neutral/caution/not_recommend"
}}

Focus on:
- Why specific skills make them a good/bad fit
- How experience relates to role needs
- What transferable skills add value
- How risks should be addressed
- Specific differentiators from other candidates

Return ONLY the JSON object, no additional text."""
