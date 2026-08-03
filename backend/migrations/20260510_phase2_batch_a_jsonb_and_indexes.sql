-- Phase 2 - Batch A
-- Date: 2026-05-10
-- Purpose:
-- 1) Convert selected JSON-string TEXT columns to JSONB
-- 2) Add high-value indexes for current query patterns
--
-- This script is designed to be idempotent where possible.

BEGIN;

-- Helper: safely parse TEXT -> JSONB with fallback.
-- If parsing fails, fallback is returned instead of failing the migration.
CREATE OR REPLACE FUNCTION public.try_parse_jsonb(input_text TEXT, fallback JSONB)
RETURNS JSONB
LANGUAGE plpgsql
AS $$
BEGIN
    IF input_text IS NULL OR btrim(input_text) = '' THEN
        RETURN fallback;
    END IF;

    RETURN input_text::jsonb;
EXCEPTION
    WHEN others THEN
        RETURN fallback;
END;
$$;

-- ======================
-- JSONB conversions
-- ======================

-- jobs.required_skills: expected JSON array
ALTER TABLE jobs
    ALTER COLUMN required_skills
    TYPE JSONB
    USING public.try_parse_jsonb(required_skills, '[]'::jsonb);

-- jobs.optional_skills: expected JSON array
ALTER TABLE jobs
    ALTER COLUMN optional_skills
    TYPE JSONB
    USING public.try_parse_jsonb(optional_skills, '[]'::jsonb);

-- candidates.skills: expected JSON array
ALTER TABLE candidates
    ALTER COLUMN skills
    TYPE JSONB
    USING public.try_parse_jsonb(skills, '[]'::jsonb);

-- ======================
-- Indexes (hot paths)
-- ======================

-- candidates list by job sorted by newest
CREATE INDEX IF NOT EXISTS idx_candidates_job_id_created_at
    ON candidates (job_id, created_at DESC);

-- jobs global list sorted by newest
CREATE INDEX IF NOT EXISTS idx_jobs_created_at
    ON jobs (created_at DESC);

-- candidates global list sorted by newest
CREATE INDEX IF NOT EXISTS idx_candidates_created_at
    ON candidates (created_at DESC);

COMMIT;

-- Optional: keep helper function for future batches.
-- If you prefer cleanup, drop it after all JSONB migrations:
-- DROP FUNCTION IF EXISTS public.try_parse_jsonb(TEXT, JSONB);
