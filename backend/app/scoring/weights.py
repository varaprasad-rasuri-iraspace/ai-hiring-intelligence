"""Scoring weights configuration"""

from dataclasses import dataclass


@dataclass
class ScoreWeights:
    """
    Scoring weights for candidate evaluation.
    Weights sum to 1.0 (100%).
    
    Category           Weight   Description
    -------------------------------------------------
    Required Skills     35%      Direct skill match
    Experience          25%      Work experience relevance
    Project Quality     15%      Project experience quality
    Transferable Skills 10%      Adaptable skills bonus
    Domain Match        10%      Industry/domain match
    Risk Penalty        -5%      Hiring risk deduction
    -------------------------------------------------
    Total              100%     (with -5% penalty space)
    """
    
    # Main scoring categories
    required_skills: float = 0.35      # 35%
    experience: float = 0.25           # 25%
    project_quality: float = 0.15     # 15%
    transferable_skills: float = 0.10  # 10%
    domain_match: float = 0.10          # 10%
    risk_penalty: float = 0.05         # -5% max penalty
    
    def validate(self) -> bool:
        """Validate that weights are properly configured"""
        # Main weights should sum to 1.0
        total = (
            self.required_skills +
            self.experience +
            self.project_quality +
            self.transferable_skills +
            self.domain_match
        )
        return abs(total - 1.0) < 0.001
    
    def get_category_score(self, category: str, raw_score: float) -> float:
        """Calculate weighted score for a category"""
        weights = {
            "skills": self.required_skills,
            "experience": self.experience,
            "project": self.project_quality,
            "transferable": self.transferable_skills,
            "domain": self.domain_match,
        }
        
        weight = weights.get(category, 0.0)
        return raw_score * weight * 10  # raw_score is 0-100, scale to 0-10


# Default weights instance
DEFAULT_WEIGHTS = ScoreWeights()
