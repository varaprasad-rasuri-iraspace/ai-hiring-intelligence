"""Token usage and cost tracking service for AI operations."""

import logging
from datetime import datetime, timezone
from dataclasses import dataclass, field, asdict
from typing import Optional
from enum import Enum
from collections import defaultdict
import threading
import json

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ModelType(Enum):
    """Supported AI models with pricing."""
    MINIMAX_M2 = "MiniMax-M2.5"
    GPT4_TURBO = "gpt-4-turbo-preview"
    GPT4 = "gpt-4"
    GPT35_TURBO = "gpt-3.5-turbo"


@dataclass
class ModelPricing:
    """Pricing per 1M tokens (as of 2024)."""
    input_cost_per_1m: float
    output_cost_per_1m: float
    
    def calculate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """Calculate cost for given token counts."""
        input_cost = (prompt_tokens / 1_000_000) * self.input_cost_per_1m
        output_cost = (completion_tokens / 1_000_000) * self.output_cost_per_1m
        return round(input_cost + output_cost, 6)


# Current pricing (update as needed)
MODEL_PRICING: dict[str, ModelPricing] = {
    "MiniMax-M2.5": ModelPricing(input_cost_per_1m=0.10, output_cost_per_1m=0.30),
    "MiniMax-M2": ModelPricing(input_cost_per_1m=0.10, output_cost_per_1m=0.30),
    "MiniMax-Text-01": ModelPricing(input_cost_per_1m=0.05, output_cost_per_1m=0.15),
    "gpt-4-turbo-preview": ModelPricing(input_cost_per_1m=10.0, output_cost_per_1m=30.0),
    "gpt-4": ModelPricing(input_cost_per_1m=30.0, output_cost_per_1m=60.0),
    "gpt-3.5-turbo": ModelPricing(input_cost_per_1m=0.5, output_cost_per_1m=1.5),
}


@dataclass
class LLMCallMetrics:
    """Metrics for a single LLM call."""
    model: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    success: bool = True
    error_message: str | None = None
    agent_name: str | None = None
    task_type: str | None = None


@dataclass
class AggregatedMetrics:
    """Aggregated metrics for reporting."""
    total_calls: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_cost_usd: float = 0.0
    total_latency_ms: float = 0.0
    success_count: int = 0
    failure_count: int = 0
    
    @property
    def success_rate(self) -> float:
        if self.total_calls == 0:
            return 0.0
        return self.success_count / self.total_calls * 100
    
    @property
    def avg_latency_ms(self) -> float:
        if self.total_calls == 0:
            return 0.0
        return self.total_latency_ms / self.total_calls
    
    def to_dict(self) -> dict:
        return {
            "total_calls": self.total_calls,
            "total_prompt_tokens": self.total_prompt_tokens,
            "total_completion_tokens": self.total_completion_tokens,
            "total_tokens": self.total_prompt_tokens + self.total_completion_tokens,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "success_rate": round(self.success_rate, 2),
        }


class MetricsCollector:
    """
    Thread-safe metrics collector for LLM usage.
    
    Usage:
        collector = MetricsCollector()
        collector.record(call_metrics)
        aggregated = collector.get_aggregated()
    """
    
    _instance: Optional["MetricsCollector"] = None
    _lock = threading.RLock()
    
    def __new__(cls) -> "MetricsCollector":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._metrics: list[LLMCallMetrics] = []
        self._by_model: dict[str, list[LLMCallMetrics]] = defaultdict(list)
        self._by_agent: dict[str, list[LLMCallMetrics]] = defaultdict(list)
        self._by_task_type: dict[str, list[LLMCallMetrics]] = defaultdict(list)
        self._initialized = True
    
    def record(self, metrics: LLMCallMetrics) -> None:
        """Record a single LLM call metric."""
        with self._lock:
            self._metrics.append(metrics)
            self._by_model[metrics.model].append(metrics)
            if metrics.agent_name:
                self._by_agent[metrics.agent_name].append(metrics)
            if metrics.task_type:
                self._by_task_type[metrics.task_type].append(metrics)
    
    def get_all(self) -> list[LLMCallMetrics]:
        """Get all recorded metrics."""
        with self._lock:
            return list(self._metrics)
    
    def get_by_model(self, model: str) -> list[LLMCallMetrics]:
        """Get metrics for a specific model."""
        with self._lock:
            return list(self._by_model.get(model, []))
    
    def get_by_agent(self, agent_name: str) -> list[LLMCallMetrics]:
        """Get metrics for a specific agent."""
        with self._lock:
            return list(self._by_agent.get(agent_name, []))
    
    def get_aggregated(self, model: str | None = None, agent: str | None = None) -> AggregatedMetrics:
        """Get aggregated metrics, optionally filtered."""
        with self._lock:
            if model:
                source = self._by_model.get(model, [])
            elif agent:
                source = self._by_agent.get(agent, [])
            else:
                source = self._metrics
            
            metrics = AggregatedMetrics()
            for m in source:
                metrics.total_calls += 1
                metrics.total_prompt_tokens += m.prompt_tokens
                metrics.total_completion_tokens += m.completion_tokens
                metrics.total_cost_usd += m.cost_usd
                metrics.total_latency_ms += m.latency_ms
                if m.success:
                    metrics.success_count += 1
                else:
                    metrics.failure_count += 1
            
            return metrics
    
    def get_summary(self) -> dict:
        """Get comprehensive summary of all metrics."""
        with self._lock:
            total = self.get_aggregated()
            
            by_model = {}
            for model, metrics_list in self._by_model.items():
                agg = AggregatedMetrics()
                for m in metrics_list:
                    agg.total_calls += 1
                    agg.total_prompt_tokens += m.prompt_tokens
                    agg.total_completion_tokens += m.completion_tokens
                    agg.total_cost_usd += m.cost_usd
                    agg.total_latency_ms += m.latency_ms
                    agg.success_count += 1 if m.success else 0
                    agg.failure_count += 0 if m.success else 1
                by_model[model] = agg.to_dict()
            
            by_agent = {}
            for agent, metrics_list in self._by_agent.items():
                agg = AggregatedMetrics()
                for m in metrics_list:
                    agg.total_calls += 1
                    agg.total_prompt_tokens += m.prompt_tokens
                    agg.total_completion_tokens += m.completion_tokens
                    agg.total_cost_usd += m.cost_usd
                    agg.total_latency_ms += m.latency_ms
                    agg.success_count += 1 if m.success else 0
                    agg.failure_count += 0 if m.success else 1
                by_agent[agent] = agg.to_dict()
            
            return {
                "overall": total.to_dict(),
                "by_model": by_model,
                "by_agent": by_agent,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }
    
    def reset(self) -> None:
        """Clear all recorded metrics."""
        with self._lock:
            self._metrics.clear()
            self._by_model.clear()
            self._by_agent.clear()
            self._by_task_type.clear()
    
    def export_json(self) -> str:
        """Export all metrics as JSON string."""
        metrics_data = [
            asdict(m) for m in self.get_all()
        ]
        return json.dumps({
            "metrics": metrics_data,
            "summary": self.get_summary(),
        }, indent=2, default=str)


def calculate_call_cost(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> float:
    """Calculate cost for a single LLM call."""
    # Try exact model match first
    if model in MODEL_PRICING:
        return MODEL_PRICING[model].calculate_cost(prompt_tokens, completion_tokens)
    
    # Try prefix match for similar models
    for pricing_model, pricing in MODEL_PRICING.items():
        if model.startswith(pricing_model.split("-")[0]):
            return pricing.calculate_cost(prompt_tokens, completion_tokens)
    
    # Default to MiniMax pricing as fallback
    default_pricing = ModelPricing(input_cost_per_1m=0.10, output_cost_per_1m=0.30)
    logger.warning(f"Unknown model '{model}', using default pricing")
    return default_pricing.calculate_cost(prompt_tokens, completion_tokens)


# Global metrics collector instance
_metrics_collector: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """Get or create the global metrics collector."""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector


def record_llm_call(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    latency_ms: float,
    success: bool,
    error_message: str | None = None,
    agent_name: str | None = None,
    task_type: str | None = None,
) -> LLMCallMetrics:
    """
    Record an LLM call with metrics.
    
    This is the main entry point for recording LLM usage.
    """
    cost = calculate_call_cost(model, prompt_tokens, completion_tokens)
    
    metrics = LLMCallMetrics(
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
        cost_usd=cost,
        latency_ms=latency_ms,
        success=success,
        error_message=error_message,
        agent_name=agent_name,
        task_type=task_type,
    )
    
    collector = get_metrics_collector()
    collector.record(metrics)
    
    # Log for monitoring
    if success:
        logger.info(
            f"LLM call recorded: model={model}, tokens={prompt_tokens + completion_tokens}, "
            f"cost=${cost:.6f}, latency={latency_ms:.0f}ms"
        )
    else:
        logger.warning(
            f"LLM call failed: model={model}, error={error_message}, "
            f"latency={latency_ms:.0f}ms"
        )
    
    return metrics
