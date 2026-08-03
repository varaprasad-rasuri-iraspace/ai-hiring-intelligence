"""Metrics API for viewing LLM usage and costs."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_db
from app.services.metrics_service import get_metrics_collector, AggregatedMetrics

router = APIRouter(prefix="/metrics", tags=["metrics"])


class MetricsSummaryResponse(BaseModel):
    """Response schema for metrics summary."""
    overall: dict
    by_model: dict
    by_agent: dict
    recorded_at: str


class MetricsDetailResponse(BaseModel):
    """Response schema for detailed metrics."""
    total_calls: int
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    total_cost_usd: float
    avg_latency_ms: float
    success_rate: float


@router.get("/", response_model=MetricsSummaryResponse)
async def get_metrics_summary():
    """
    Get aggregated metrics summary for all LLM calls.
    
    Returns:
        - Overall metrics (total calls, tokens, cost, latency, success rate)
        - Breakdown by model
        - Breakdown by agent
    """
    collector = get_metrics_collector()
    summary = collector.get_summary()
    return MetricsSummaryResponse(**summary)


@router.get("/overall", response_model=MetricsDetailResponse)
async def get_overall_metrics():
    """
    Get overall aggregated metrics.
    """
    collector = get_metrics_collector()
    aggregated = collector.get_aggregated()
    return MetricsDetailResponse(**aggregated.to_dict())


@router.get("/model/{model_name}", response_model=MetricsDetailResponse)
async def get_model_metrics(model_name: str):
    """
    Get metrics for a specific model.
    
    Args:
        model_name: The model identifier (e.g., "MiniMax-M2.5", "gpt-4-turbo-preview")
    """
    collector = get_metrics_collector()
    aggregated = collector.get_aggregated(model=model_name)
    return MetricsDetailResponse(**aggregated.to_dict())


@router.get("/agent/{agent_name}", response_model=MetricsDetailResponse)
async def get_agent_metrics(agent_name: str):
    """
    Get metrics for a specific agent.
    
    Args:
        agent_name: The agent name (e.g., "JDUnderstandingAgent", "SkillsMatchAgent")
    """
    collector = get_metrics_collector()
    aggregated = collector.get_aggregated(agent=agent_name)
    return MetricsDetailResponse(**aggregated.to_dict())


@router.post("/reset")
async def reset_metrics():
    """
    Reset all recorded metrics.
    
    Warning: This clears all historical data. Use with caution.
    """
    collector = get_metrics_collector()
    collector.reset()
    return {"message": "Metrics reset successfully", "recorded_at": collector.get_summary()["recorded_at"]}


@router.get("/export")
async def export_metrics():
    """
    Export all metrics as JSON.
    
    Returns the complete metrics data including individual call records.
    """
    collector = get_metrics_collector()
    return collector.export_json()