"""Unit tests for safe JSON parsing helpers."""

import os

# Provide required settings before importing app modules.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api.jobs import safe_parse_json as parse_job_json  # noqa: E402
from app.api.candidates import safe_parse_json as parse_candidate_json  # noqa: E402


def test_safe_parse_json_returns_default_for_none():
    assert parse_job_json(None, default=[]) == []
    assert parse_candidate_json(None, default={}) == {}


def test_safe_parse_json_parses_valid_json():
    parsed = parse_job_json('["python", "sql"]', default=[])
    assert parsed == ["python", "sql"]


def test_safe_parse_json_returns_default_for_invalid_json():
    parsed = parse_candidate_json("{invalid json", default=[])
    assert parsed == []
