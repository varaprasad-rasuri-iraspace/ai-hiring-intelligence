"""Unit tests for list endpoint pagination bounds."""

import inspect
import os

from annotated_types import Ge, Le
from fastapi.params import Query

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api.jobs import list_jobs  # noqa: E402
from app.api.candidates import list_all_candidates  # noqa: E402


def _query_default(fn, param_name: str) -> Query:
    signature = inspect.signature(fn)
    return signature.parameters[param_name].default


def test_list_jobs_limit_offset_query_bounds():
    limit = _query_default(list_jobs, "limit")
    offset = _query_default(list_jobs, "offset")

    assert isinstance(limit, Query)
    assert isinstance(offset, Query)
    assert any(isinstance(meta, Ge) and meta.ge == 1 for meta in limit.metadata)
    assert any(isinstance(meta, Le) and meta.le == 200 for meta in limit.metadata)
    assert any(isinstance(meta, Ge) and meta.ge == 0 for meta in offset.metadata)


def test_list_all_candidates_limit_offset_query_bounds():
    limit = _query_default(list_all_candidates, "limit")
    offset = _query_default(list_all_candidates, "offset")

    assert isinstance(limit, Query)
    assert isinstance(offset, Query)
    assert any(isinstance(meta, Ge) and meta.ge == 1 for meta in limit.metadata)
    assert any(isinstance(meta, Le) and meta.le == 200 for meta in limit.metadata)
    assert any(isinstance(meta, Ge) and meta.ge == 0 for meta in offset.metadata)
