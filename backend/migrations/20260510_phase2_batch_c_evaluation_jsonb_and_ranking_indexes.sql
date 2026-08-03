-- Phase 2 - Batch C
-- Date: 2026-05-10
-- Purpose:
-- 1) Convert evaluation JSON-string TEXT columns to JSONB
-- 2) Add ranking query indexes
--
-- This script is designed to be idempotent where possible.

BEGIN;

-- Helper: safely parse TEXT -> JSONB with fallback.
-- (Created in Batch A; included here defensively.)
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

ALTER TABLE evaluations
    ALTER COLUMN matched_skills
    TYPE JSONB
    USING public.try_parse_jsonb(matched_skills, '[]'::jsonb);

ALTER TABLE evaluations
    ALTER COLUMN missing_skills
    TYPE JSONB
    USING public.try_parse_jsonb(missing_skills, '[]'::jsonb);

ALTER TABLE evaluations
    ALTER COLUMN transferable_skills
    TYPE JSONB
    USING public.try_parse_jsonb(transferable_skills, '{}'::jsonb);

ALTER TABLE evaluations
    ALTER COLUMN risks
    TYPE JSONB
    USING public.try_parse_jsonb(risks, '[]'::jsonb);

ALTER TABLE evaluations
    ALTER COLUMN strengths
    TYPE JSONB
    USING public.try_parse_jsonb(strengths, '[]'::jsonb);

ALTER TABLE evaluations
    ALTER COLUMN weaknesses
    TYPE JSONB
    USING public.try_parse_jsonb(weaknesses, '[]'::jsonb);

ALTER TABLE evaluations
    ALTER COLUMN interview_focus
    TYPE JSONB
    USING public.try_parse_jsonb(interview_focus, '[]'::jsonb);

ALTER TABLE evaluations
    ALTER COLUMN suggested_questions
    TYPE JSONB
    USING public.try_parse_jsonb(suggested_questions, '[]'::jsonb);

-- ======================
-- Indexes (hot paths)
-- ======================

CREATE INDEX IF NOT EXISTS idx_rankings_job_rank
    ON rankings (job_id, rank);

CREATE INDEX IF NOT EXISTS idx_rankings_candidate_created_at
    ON rankings (candidate_id, created_at DESC);

COMMIT;
