-- Phase 2 - Batch B
-- Date: 2026-05-10
-- Purpose:
-- 1) Convert candidate detail JSON-string TEXT columns to JSONB
-- 2) Add index for latest-evaluation lookup path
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

-- candidates.experience_details: expected JSON array/object
ALTER TABLE candidates
    ALTER COLUMN experience_details
    TYPE JSONB
    USING public.try_parse_jsonb(experience_details, '[]'::jsonb);

-- candidates.education: expected JSON array/object
ALTER TABLE candidates
    ALTER COLUMN education
    TYPE JSONB
    USING public.try_parse_jsonb(education, '[]'::jsonb);

-- candidates.certifications: expected JSON array/object
ALTER TABLE candidates
    ALTER COLUMN certifications
    TYPE JSONB
    USING public.try_parse_jsonb(certifications, '[]'::jsonb);

-- ======================
-- Indexes (hot paths)
-- ======================

-- evaluation lookup: latest evaluation by candidate
CREATE INDEX IF NOT EXISTS idx_evaluations_candidate_created_at
    ON evaluations (candidate_id, created_at DESC);

COMMIT;
