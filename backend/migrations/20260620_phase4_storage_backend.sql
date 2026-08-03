-- Phase 4 - Resume Storage observability
-- Date: 2026-06-20
--
-- Adds a `storage_backend` column to `resumes` so we can record where each
-- uploaded file lives: "supabase" (Supabase Storage via S3-compatible API),
-- "s3" (any other S3-compatible bucket), or "local" (local-disk fallback -
-- dev / Render ephemeral disk only).
--
-- Safe to run on an existing DB: column is added nullable then back-filled,
-- then made NOT NULL with a server-side default so future inserts also work.

BEGIN;

ALTER TABLE resumes
    ADD COLUMN IF NOT EXISTS storage_backend VARCHAR(20) NULL;

UPDATE resumes
SET storage_backend = 'local'
WHERE storage_backend IS NULL;

ALTER TABLE resumes
    ALTER COLUMN storage_backend SET DEFAULT 'local';

ALTER TABLE resumes
    ALTER COLUMN storage_backend SET NOT NULL;

CREATE INDEX IF NOT EXISTS idx_resumes_storage_backend
    ON resumes (storage_backend);

COMMIT;
