"""Unit tests for the ResumeStorageService (Phase 4)."""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

# Provide required settings before importing app modules.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")


@pytest.fixture
def clean_env(monkeypatch):
    """Make sure no RESUME_STORAGE_* env vars leak in from the host."""
    for key in (
        "RESUME_STORAGE_ENDPOINT_URL",
        "RESUME_STORAGE_BUCKET",
        "RESUME_STORAGE_ACCESS_KEY_ID",
        "RESUME_STORAGE_SECRET_ACCESS_KEY",
        "RESUME_STORAGE_REGION",
        "RESUME_STORAGE_FORCE_PATH_STYLE",
    ):
        monkeypatch.delenv(key, raising=False)
    return monkeypatch


def _make_settings(**overrides):
    """Build a stub settings object compatible with ResumeStorageService."""
    base = dict(
        upload_dir="./uploads",
        resume_storage_bucket="",
        resume_storage_endpoint_url="",
        resume_storage_access_key_id="",
        resume_storage_secret_access_key="",
        resume_storage_region="us-east-1",
        resume_storage_force_path_style=True,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def _s3_settings(**overrides):
    """Settings dict that fully configures S3-compatible storage."""
    return _make_settings(
        resume_storage_endpoint_url="https://s3.amazonaws.com",
        resume_storage_bucket="resumes",
        resume_storage_access_key_id="AKIA-FAKE",
        resume_storage_secret_access_key="secret",
        **overrides,
    )


def _build_service(settings_obj, fake_client=None):
    """Construct ResumeStorageService with the given settings + boto3 client."""
    from app.services.resume_storage_service import ResumeStorageService

    if fake_client is None:
        fake_client = MagicMock()

    settings_patch = patch(
        "app.services.resume_storage_service.settings",
        settings_obj,
    )
    boto_patch = patch(
        "app.services.resume_storage_service.boto3.client",
        return_value=fake_client,
    )

    if settings_obj.configured if hasattr(settings_obj, "configured") else False:
        # Will be configured -> boto3.client will be called.
        with settings_patch:
            with boto_patch:
                service = ResumeStorageService()
    else:
        with settings_patch:
            service = ResumeStorageService()

    return service, fake_client


def test_storage_backend_local_when_not_configured(clean_env):
    """When no env vars are set the service should report 'local'."""
    from app.services.resume_storage_service import ResumeStorageService

    with patch(
        "app.services.resume_storage_service.settings",
        _make_settings(),
    ):
        service = ResumeStorageService()

    assert service.is_configured() is False
    assert service.storage_backend == "local"


def test_storage_backend_supabase_for_supabase_endpoint(clean_env):
    """An endpoint URL containing '/storage/v1/s3' on supabase.co => 'supabase'."""
    from app.services.resume_storage_service import ResumeStorageService

    settings = _make_settings(
        resume_storage_endpoint_url="https://abcdef.supabase.co/storage/v1/s3",
        resume_storage_bucket="resumes",
        resume_storage_access_key_id="AKIA-FAKE",
        resume_storage_secret_access_key="secret",
    )
    fake_client = MagicMock()

    with patch("app.services.resume_storage_service.settings", settings):
        with patch(
            "app.services.resume_storage_service.boto3.client",
            return_value=fake_client,
        ) as boto_client:
            service = ResumeStorageService()

    assert service.is_configured() is True
    assert service.storage_backend == "supabase"
    boto_client.assert_called_once()
    kwargs = boto_client.call_args.kwargs
    assert kwargs["endpoint_url"] == "https://abcdef.supabase.co/storage/v1/s3"


def test_storage_backend_s3_for_other_endpoint(clean_env):
    """An S3-compatible endpoint that is NOT Supabase => 's3'."""
    from app.services.resume_storage_service import ResumeStorageService

    settings = _s3_settings()
    fake_client = MagicMock()

    with patch("app.services.resume_storage_service.settings", settings):
        with patch(
            "app.services.resume_storage_service.boto3.client",
            return_value=fake_client,
        ):
            service = ResumeStorageService()

    assert service.is_configured() is True
    assert service.storage_backend == "s3"


def test_storage_service_unconfigured_when_any_credential_missing(clean_env):
    """All four required env vars must be present, otherwise fall back to local."""
    from app.services.resume_storage_service import ResumeStorageService

    settings = _make_settings(
        resume_storage_endpoint_url="https://s3.amazonaws.com",
        resume_storage_bucket="resumes",
        resume_storage_access_key_id="",  # missing
        resume_storage_secret_access_key="secret",
    )

    with patch("app.services.resume_storage_service.settings", settings):
        service = ResumeStorageService()

    assert service.is_configured() is False
    assert service.storage_backend == "local"


@pytest.mark.asyncio
async def test_store_resume_local_fallback_writes_to_disk(tmp_path, clean_env):
    """Without S3 credentials, store_resume writes to local upload_dir."""
    from app.services.resume_storage_service import ResumeStorageService

    settings = _make_settings(upload_dir=str(tmp_path))
    with patch("app.services.resume_storage_service.settings", settings):
        service = ResumeStorageService()

    ref = await service.store_resume(b"hello", "abc.pdf", "application/pdf")

    assert ref == str(tmp_path / "abc.pdf")
    assert (tmp_path / "abc.pdf").read_bytes() == b"hello"


@pytest.mark.asyncio
async def test_store_resume_uses_s3_when_configured(clean_env):
    """When configured, store_resume should call boto3 put_object and return the object key."""
    from app.services.resume_storage_service import ResumeStorageService

    settings = _s3_settings()
    fake_client = MagicMock()

    with patch("app.services.resume_storage_service.settings", settings):
        with patch(
            "app.services.resume_storage_service.boto3.client",
            return_value=fake_client,
        ):
            service = ResumeStorageService()

    ref = await service.store_resume(b"hello", "abc.pdf", "application/pdf")

    assert ref == "abc.pdf"  # S3 path style: the object key itself
    fake_client.put_object.assert_called_once()
    call_kwargs = fake_client.put_object.call_args.kwargs
    assert call_kwargs["Bucket"] == "resumes"
    assert call_kwargs["Key"] == "abc.pdf"
    assert call_kwargs["Body"] == b"hello"
    assert call_kwargs["ContentType"] == "application/pdf"


@pytest.mark.asyncio
async def test_materialize_resume_returns_original_path_when_unconfigured(clean_env):
    """Without S3 configured, materialize_resume should be a no-op pass-through."""
    from app.services.resume_storage_service import ResumeStorageService

    with patch(
        "app.services.resume_storage_service.settings",
        _make_settings(),
    ):
        service = ResumeStorageService()

    path, created = await service.materialize_resume("/tmp/already-here.pdf")
    assert path == "/tmp/already-here.pdf"
    assert created is False


@pytest.mark.asyncio
async def test_materialize_resume_downloads_from_s3(clean_env):
    """With S3 configured, materialize_resume should download to a temp file."""
    from app.services.resume_storage_service import ResumeStorageService

    settings = _s3_settings()
    fake_client = MagicMock()

    def fake_download(bucket, key, file_obj):
        file_obj.write(b"downloaded-content")

    fake_client.download_fileobj.side_effect = fake_download

    with patch("app.services.resume_storage_service.settings", settings):
        with patch(
            "app.services.resume_storage_service.boto3.client",
            return_value=fake_client,
        ):
            service = ResumeStorageService()

    path, created = await service.materialize_resume("abc.pdf")

    assert created is True
    assert os.path.exists(path)
    try:
        assert Path(path).read_bytes() == b"downloaded-content"
    finally:
        os.remove(path)

    fake_client.download_fileobj.assert_called_once()
    assert fake_client.download_fileobj.call_args.args[0] == "resumes"
    assert fake_client.download_fileobj.call_args.args[1] == "abc.pdf"


@pytest.mark.asyncio
async def test_materialize_resume_raises_storage_error_on_client_error(clean_env):
    """A boto3 ClientError on download should raise StorageError."""
    from botocore.exceptions import ClientError

    from app.services.resume_storage_service import ResumeStorageService, StorageError

    settings = _s3_settings()
    fake_client = MagicMock()
    fake_client.download_fileobj.side_effect = ClientError(
        {"Error": {"Code": "NoSuchKey", "Message": "Not Found"}},
        "GetObject",
    )

    with patch("app.services.resume_storage_service.settings", settings):
        with patch(
            "app.services.resume_storage_service.boto3.client",
            return_value=fake_client,
        ):
            service = ResumeStorageService()

    with pytest.raises(StorageError):
        await service.materialize_resume("missing.pdf")


@pytest.mark.asyncio
async def test_delete_removes_local_file(tmp_path, clean_env):
    """Local-disk delete should remove the file."""
    from app.services.resume_storage_service import ResumeStorageService

    settings = _make_settings(upload_dir=str(tmp_path))
    target = tmp_path / "x.pdf"
    target.write_bytes(b"hi")

    with patch("app.services.resume_storage_service.settings", settings):
        service = ResumeStorageService()

    await service.delete(str(target))
    assert not target.exists()


@pytest.mark.asyncio
async def test_delete_calls_s3_when_configured(clean_env):
    """When configured, delete should call s3.delete_object."""
    from app.services.resume_storage_service import ResumeStorageService

    settings = _s3_settings()
    fake_client = MagicMock()

    with patch("app.services.resume_storage_service.settings", settings):
        with patch(
            "app.services.resume_storage_service.boto3.client",
            return_value=fake_client,
        ):
            service = ResumeStorageService()

    await service.delete("abc.pdf")

    fake_client.delete_object.assert_called_once_with(Bucket="resumes", Key="abc.pdf")


@pytest.mark.asyncio
async def test_delete_swallows_s3_errors(clean_env):
    """A delete failure on S3 should be logged but NOT raise (best-effort cleanup)."""
    from botocore.exceptions import ClientError

    from app.services.resume_storage_service import ResumeStorageService

    settings = _s3_settings()
    fake_client = MagicMock()
    fake_client.delete_object.side_effect = ClientError(
        {"Error": {"Code": "AccessDenied", "Message": "nope"}},
        "DeleteObject",
    )

    with patch("app.services.resume_storage_service.settings", settings):
        with patch(
            "app.services.resume_storage_service.boto3.client",
            return_value=fake_client,
        ):
            service = ResumeStorageService()

    # Must NOT raise.
    await service.delete("abc.pdf")
