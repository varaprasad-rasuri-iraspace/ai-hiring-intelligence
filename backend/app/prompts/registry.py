"""Prompt versioning and registry system for AI agents."""

import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class PromptVersion:
    """Version information for a prompt."""
    version: str
    prompt: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str = "system"
    description: str = ""
    
    @property
    def checksum(self) -> str:
        """Generate checksum for the prompt content."""
        return hashlib.sha256(self.prompt.encode()).hexdigest()[:16]
    
    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "checksum": self.checksum,
            "prompt_length": len(self.prompt),
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
            "description": self.description,
        }


@dataclass
class PromptConfig:
    """Configuration for an agent's prompts."""
    agent_name: str
    system_prompt_key: str
    user_prompt_key: str
    current_version: str
    available_versions: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "agent_name": self.agent_name,
            "system_prompt_key": self.system_prompt_key,
            "user_prompt_key": self.user_prompt_key,
            "current_version": self.current_version,
            "available_versions": self.available_versions,
        }


class PromptRegistry:
    """
    Registry for managing prompt versions across all agents.
    
    Usage:
        registry = PromptRegistry()
        
        # Add a new version
        registry.add_version("JDUnderstandingAgent", "v1.0", system_prompt, user_prompt)
        
        # Get current prompt
        system, user = registry.get_prompts("JDUnderstandingAgent")
        
        # Rollback to previous version
        registry.rollback("JDUnderstandingAgent", "v0.9")
    """
    
    def __init__(self):
        self._versions: dict[str, dict[str, dict[str, str]]] = {}  # agent -> version -> {system, user}
        self._metadata: dict[str, dict[str, PromptVersion]] = {}  # agent -> version -> metadata
        self._current_versions: dict[str, str] = {}  # agent -> current version
        self._initialized = False
    
    def initialize(self) -> None:
        """Initialize with default prompts from the prompts module."""
        if self._initialized:
            return
        
        # Import all prompt modules to register defaults
        try:
            from app.prompts import jd_agent, skills_agent, resume_agent, experience_agent
            from app.prompts import risk_agent, transferable_agent, justification_agent, interview_agent
            
            # Register JD Understanding Agent
            self._register_agent_prompts(
                "JDUnderstandingAgent",
                jd_agent.JD_AGENT_SYSTEM_PROMPT,
                jd_agent.JD_AGENT_USER_PROMPT,
                "v1.0",
                "Initial prompt version based on requirements analysis"
            )
            
            # Register Skills Match Agent
            self._register_agent_prompts(
                "SkillsMatchAgent",
                skills_agent.SKILLS_AGENT_SYSTEM_PROMPT,
                skills_agent.SKILLS_AGENT_USER_PROMPT,
                "v1.0",
                "Initial prompt version for skill matching"
            )
            
            # Register Resume Parsing Agent
            self._register_agent_prompts(
                "ResumeParsingAgent",
                resume_agent.RESUME_AGENT_SYSTEM_PROMPT,
                resume_agent.RESUME_AGENT_USER_PROMPT,
                "v1.0",
                "Initial prompt version for resume parsing"
            )
            
            # Register Experience Evaluation Agent
            self._register_agent_prompts(
                "ExperienceEvaluationAgent",
                experience_agent.EXPERIENCE_AGENT_SYSTEM_PROMPT,
                experience_agent.EXPERIENCE_AGENT_USER_PROMPT,
                "v1.0",
                "Initial prompt version for experience evaluation"
            )
            
            # Register Risk Analysis Agent
            self._register_agent_prompts(
                "RiskAnalysisAgent",
                risk_agent.RISK_AGENT_SYSTEM_PROMPT,
                risk_agent.RISK_AGENT_USER_PROMPT,
                "v1.0",
                "Initial prompt version for risk analysis"
            )
            
            self._initialized = True
            logger.info(f"Prompt registry initialized with {len(self._versions)} agents")
            
        except ImportError as e:
            logger.warning(f"Could not import all prompt modules: {e}")
            self._initialized = True
    
    def _register_agent_prompts(
        self,
        agent_name: str,
        system_prompt: str,
        user_prompt: str,
        version: str,
        description: str = "",
    ) -> None:
        """Register prompts for an agent."""
        if agent_name not in self._versions:
            self._versions[agent_name] = {}
            self._metadata[agent_name] = {}
        
        self._versions[agent_name][version] = {
            "system": system_prompt,
            "user": user_prompt,
        }
        
        self._metadata[agent_name][version] = PromptVersion(
            version=version,
            prompt=system_prompt + user_prompt,  # Combined for checksum
            description=description,
        )
        
        # Set as current version if not already set
        if agent_name not in self._current_versions:
            self._current_versions[agent_name] = version
    
    def add_version(
        self,
        agent_name: str,
        version: str,
        system_prompt: str,
        user_prompt: str,
        description: str = "",
    ) -> PromptVersion:
        """Add a new version of prompts for an agent."""
        if agent_name not in self._versions:
            self._versions[agent_name] = {}
            self._metadata[agent_name] = {}
        
        self._versions[agent_name][version] = {
            "system": system_prompt,
            "user": user_prompt,
        }
        
        prompt_version = PromptVersion(
            version=version,
            prompt=system_prompt + user_prompt,
            description=description,
        )
        
        self._metadata[agent_name][version] = prompt_version
        
        logger.info(f"Added prompt version {version} for {agent_name}")
        
        return prompt_version
    
    def get_prompts(self, agent_name: str, version: Optional[str] = None) -> tuple[str, str] | None:
        """Get system and user prompts for an agent."""
        if agent_name not in self._versions:
            logger.warning(f"Agent {agent_name} not found in prompt registry")
            return None
        
        if version is None:
            version = self._current_versions.get(agent_name, "v1.0")
        
        if version not in self._versions[agent_name]:
            logger.warning(f"Version {version} not found for {agent_name}")
            return None
        
        prompts = self._versions[agent_name][version]
        return prompts["system"], prompts["user"]
    
    def set_current_version(self, agent_name: str, version: str) -> bool:
        """Set the current active version for an agent."""
        if agent_name not in self._versions:
            logger.error(f"Agent {agent_name} not found in prompt registry")
            return False
        
        if version not in self._versions[agent_name]:
            logger.error(f"Version {version} not found for {agent_name}")
            return False
        
        old_version = self._current_versions.get(agent_name)
        self._current_versions[agent_name] = version
        logger.info(f"Changed {agent_name} from {old_version} to {version}")
        
        return True
    
    def rollback(self, agent_name: str, version: str) -> bool:
        """Rollback to a previous version."""
        return self.set_current_version(agent_name, version)
    
    def get_version_info(self, agent_name: str, version: str) -> dict | None:
        """Get metadata about a specific version."""
        if agent_name not in self._metadata:
            return None
        
        if version not in self._metadata[agent_name]:
            return None
        
        return self._metadata[agent_name][version].to_dict()
    
    def list_versions(self, agent_name: str) -> list[dict]:
        """List all versions for an agent."""
        if agent_name not in self._metadata:
            return []
        
        return [
            v.to_dict() for v in self._metadata[agent_name].values()
        ]
    
    def get_all_agents(self) -> list[str]:
        """Get list of all registered agents."""
        return list(self._versions.keys())
    
    def get_summary(self) -> dict:
        """Get a summary of the entire registry."""
        return {
            agent: {
                "current_version": self._current_versions.get(agent, "unknown"),
                "available_versions": list(self._versions.get(agent, {}).keys()),
                "version_count": len(self._versions.get(agent, {})),
            }
            for agent in self._versions.keys()
        }


# Global registry instance
_prompt_registry: Optional[PromptRegistry] = None


def get_prompt_registry() -> PromptRegistry:
    """Get or create the global prompt registry."""
    global _prompt_registry
    if _prompt_registry is None:
        _prompt_registry = PromptRegistry()
        _prompt_registry.initialize()
    return _prompt_registry


def compare_prompts(prompts1: str, prompts2: str) -> dict:
    """
    Compare two sets of prompts and return diff information.
    
    Returns:
        - added_lines: Lines in prompts2 but not in prompts1
        - removed_lines: Lines in prompts1 but not in prompts2
        - similarity: Percentage of shared content
    """
    set1 = set(prompts1.split('\n'))
    set2 = set(prompts2.split('\n'))
    
    common = set1 & set2
    added = set2 - set1
    removed = set1 - set2
    
    total = len(set1 | set2)
    similarity = (len(common) / total * 100) if total > 0 else 100
    
    return {
        "added_lines": list(added),
        "removed_lines": list(removed),
        "similarity_percent": round(similarity, 2),
    }