"""Prompts API for managing prompt versions."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.prompts.registry import get_prompt_registry

router = APIRouter(prefix="/prompts", tags=["prompts"])


class PromptVersionResponse(BaseModel):
    """Response schema for prompt version."""
    version: str
    checksum: str
    prompt_length: int
    created_at: str
    created_by: str
    description: str


class AgentPromptsResponse(BaseModel):
    """Response schema for agent prompts."""
    agent_name: str
    current_version: str
    available_versions: list[str]
    system_prompt: str
    user_prompt: str


class PromptSummaryResponse(BaseModel):
    """Response schema for prompt registry summary."""
    agents: dict


@router.get("/registry", response_model=PromptSummaryResponse)
async def get_prompt_registry_summary():
    """
    Get summary of all prompts in the registry.
    
    Returns:
        - List of all agents with their current versions
        - Number of versions available per agent
    """
    registry = get_prompt_registry()
    return PromptSummaryResponse(agents=registry.get_summary())


@router.get("/agent/{agent_name}")
async def get_agent_prompts(
    agent_name: str,
    version: Optional[str] = None,
):
    """
    Get prompts for a specific agent.
    
    Args:
        agent_name: Name of the agent (e.g., "JDUnderstandingAgent")
        version: Optional specific version to retrieve
        
    Returns:
        - Current version and available versions
        - System and user prompts
    """
    registry = get_prompt_registry()
    prompts = registry.get_prompts(agent_name, version)
    
    if prompts is None:
        raise HTTPException(
            status_code=404,
            detail=f"Agent {agent_name} not found in prompt registry"
        )
    
    system_prompt, user_prompt = prompts
    
    return AgentPromptsResponse(
        agent_name=agent_name,
        current_version=version or registry._current_versions.get(agent_name, "unknown"),
        available_versions=[v["version"] for v in registry.list_versions(agent_name)],
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )


@router.get("/agent/{agent_name}/versions")
async def list_agent_versions(agent_name: str):
    """
    List all versions of prompts for an agent.
    
    Args:
        agent_name: Name of the agent
        
    Returns:
        - List of version metadata (checksum, created_at, description)
    """
    registry = get_prompt_registry()
    versions = registry.list_versions(agent_name)
    
    if not versions:
        raise HTTPException(
            status_code=404,
            detail=f"Agent {agent_name} not found in prompt registry"
        )
    
    return {"agent_name": agent_name, "versions": versions}


@router.get("/agent/{agent_name}/version/{version}")
async def get_version_info(agent_name: str, version: str):
    """
    Get metadata about a specific prompt version.
    
    Args:
        agent_name: Name of the agent
        version: Version identifier
        
    Returns:
        - Version metadata (checksum, created_at, description, prompt length)
    """
    registry = get_prompt_registry()
    info = registry.get_version_info(agent_name, version)
    
    if info is None:
        raise HTTPException(
            status_code=404,
            detail=f"Version {version} not found for {agent_name}"
        )
    
    return info


@router.post("/agent/{agent_name}/rollback/{version}")
async def rollback_version(agent_name: str, version: str):
    """
    Rollback to a previous version of prompts.
    
    Args:
        agent_name: Name of the agent
        version: Version to rollback to
        
    Returns:
        - Success message and new current version
    """
    registry = get_prompt_registry()
    
    if registry.set_current_version(agent_name, version):
        return {
            "message": f"Successfully rolled back {agent_name} to version {version}",
            "current_version": version,
        }
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Could not rollback to version {version}"
        )