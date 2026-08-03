"""Scoring Engine - Calculates candidate scores"""

from dataclasses import dataclass
from typing import TypedDict
from app.scoring.weights import ScoreWeights, DEFAULT_WEIGHTS


class ScoreBreakdown(TypedDict):
    """Detailed score breakdown"""
    skills: float
    experience: float
    project: float
    transferable: float
    domain: float
    risk_penalty: float
    total: float


class ScoringEngine:
    """
    Engine for calculating final candidate scores.
    
    Score = (Skills Score * 0.35) + 
            (Experience Score * 0.25) + 
            (Project Score * 0.15) + 
            (Transferable Score * 0.10) + 
            (Domain Score * 0.10) - 
            Risk Penalty
    
    Final score is on a scale of 0-10.
    """
    
    def __init__(self, weights: ScoreWeights = DEFAULT_WEIGHTS):
        self.weights = weights
    
    def calculate(
        self,
        skills_percentage: float,
        experience_score: float,
        project_score: float = 50.0,
        transferable_score: float = 0.0,
        domain_match_score: float = 50.0,
        risk_score: float = 0.0,
    ) -> tuple[float, ScoreBreakdown]:
        """
        Calculate final candidate score.
        
        Args:
            skills_percentage: Skills match percentage (0-100)
            experience_score: Experience evaluation score (0-100)
            project_score: Project quality score (0-100)
            transferable_score: Transferable skills score (0-1)
            domain_match_score: Domain match score (0-100)
            risk_score: Risk score (0-100, lower is better)
            
        Returns:
            Tuple of (final_score, score_breakdown)
        """
        # Calculate category scores (0-10 scale)
        skills_score = (skills_percentage / 100) * 10 * self.weights.required_skills
        experience_score_scaled = (experience_score / 100) * 10 * self.weights.experience
        project_score_scaled = (project_score / 100) * 10 * self.weights.project_quality
        transferable_score_scaled = transferable_score * 10 * self.weights.transferable_skills
        domain_score_scaled = (domain_match_score / 100) * 10 * self.weights.domain_match
        
        # Calculate risk penalty
        # risk_score: 0 = no risk, 100 = high risk
        # penalty: 0 to -0.5 (5% max penalty)
        if risk_score <= 30:
            risk_penalty = 0.0
        elif risk_score >= 70:
            risk_penalty = 0.5
        else:
            normalized = (risk_score - 30) / 40
            risk_penalty = 0.5 * normalized
        
        # Calculate total score
        total_score = (
            skills_score +
            experience_score_scaled +
            project_score_scaled +
            transferable_score_scaled +
            domain_score_scaled -
            risk_penalty
        )
        
        # Clamp to 0-10 range
        total_score = max(0.0, min(10.0, total_score))
        
        # Build breakdown
        breakdown: ScoreBreakdown = {
            "skills": round(skills_score, 2),
            "experience": round(experience_score_scaled, 2),
            "project": round(project_score_scaled, 2),
            "transferable": round(transferable_score_scaled, 2),
            "domain": round(domain_score_scaled, 2),
            "risk_penalty": round(-risk_penalty, 2),
            "total": round(total_score, 2),
        }
        
        return total_score, breakdown
    
    def calculate_percentile(
        self,
        candidate_score: float,
        all_scores: list[float],
    ) -> float:
        """
        Calculate candidate's percentile rank.
        
        Args:
            candidate_score: Candidate's final score
            all_scores: List of all candidates' scores
            
        Returns:
            Percentile rank (0-100)
        """
        if not all_scores:
            return 0.0
        
        # Count how many scores are below this candidate's score
        below_count = sum(1 for s in all_scores if s < candidate_score)
        
        # Calculate percentile
        percentile = (below_count / len(all_scores)) * 100
        
        return round(percentile, 1)
    
    def get_score_grade(self, score: float) -> str:
        """
        Get letter grade for a score.
        
        Args:
            score: Final score (0-10)
            
        Returns:
            Letter grade (A, B, C, D, F)
        """
        if score >= 9.0:
            return "A+"
        elif score >= 8.5:
            return "A"
        elif score >= 8.0:
            return "A-"
        elif score >= 7.5:
            return "B+"
        elif score >= 7.0:
            return "B"
        elif score >= 6.5:
            return "B-"
        elif score >= 6.0:
            return "C+"
        elif score >= 5.5:
            return "C"
        elif score >= 5.0:
            return "C-"
        elif score >= 4.0:
            return "D"
        else:
            return "F"
