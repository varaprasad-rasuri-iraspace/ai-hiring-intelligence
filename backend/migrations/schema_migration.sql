-- AI Hiring Intelligence - Database Schema Migration
-- Run this script in Supabase SQL Editor to fix missing columns

-- ============================================
-- JOBS TABLE
-- ============================================
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS raw_description TEXT;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS role VARCHAR(100);
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS required_skills TEXT;  -- JSON array
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS optional_skills TEXT;  -- JSON array
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS experience_level VARCHAR(50);
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS seniority VARCHAR(50);
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS domain VARCHAR(100);
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS is_analyzed BOOLEAN DEFAULT FALSE;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();

-- ============================================
-- CANDIDATES TABLE
-- ============================================
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS phone VARCHAR(50);
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS raw_resume_text TEXT;
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS skills TEXT;  -- JSON array
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS years_experience INTEGER;
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS experience_details TEXT;  -- JSON
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS education TEXT;  -- JSON
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS certifications TEXT;  -- JSON
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS is_parsed BOOLEAN DEFAULT FALSE;
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS parsing_confidence DOUBLE PRECISION;
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();

-- ============================================
-- RESUMES TABLE
-- ============================================
ALTER TABLE resumes ADD COLUMN IF NOT EXISTS original_filename VARCHAR(255);
ALTER TABLE resumes ADD COLUMN IF NOT EXISTS file_path VARCHAR(500);
ALTER TABLE resumes ADD COLUMN IF NOT EXISTS file_size INTEGER;
ALTER TABLE resumes ADD COLUMN IF NOT EXISTS file_type VARCHAR(50);
ALTER TABLE resumes ADD COLUMN IF NOT EXISTS is_parsed BOOLEAN DEFAULT FALSE;
ALTER TABLE resumes ADD COLUMN IF NOT EXISTS parse_error VARCHAR(500);
ALTER TABLE resumes ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();

-- ============================================
-- EVALUATIONS TABLE
-- ============================================
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS matched_skills TEXT;  -- JSON array
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS missing_skills TEXT;  -- JSON array
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS transferable_skills TEXT;  -- JSON
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS skills_match_percentage DOUBLE PRECISION;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS experience_score DOUBLE PRECISION;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS experience_analysis TEXT;  -- JSON
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS risks TEXT;  -- JSON array
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS risk_score DOUBLE PRECISION;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS strengths TEXT;  -- JSON array
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS weaknesses TEXT;  -- JSON array
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS reasoning TEXT;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS recommendation TEXT;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS interview_focus TEXT;  -- JSON array
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS suggested_questions TEXT;  -- JSON array
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS skills_score DOUBLE PRECISION;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS project_score DOUBLE PRECISION;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS domain_score DOUBLE PRECISION;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS transferable_score DOUBLE PRECISION;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS final_score DOUBLE PRECISION;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS is_complete BOOLEAN DEFAULT FALSE;
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS evaluation_error VARCHAR(500);
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();
ALTER TABLE evaluations ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();

-- ============================================
-- RANKINGS TABLE
-- ============================================
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS evaluation_id INTEGER REFERENCES evaluations(id) ON DELETE CASCADE;
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS job_id INTEGER REFERENCES jobs(id) ON DELETE CASCADE;
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS candidate_id INTEGER REFERENCES candidates(id) ON DELETE CASCADE;
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS rank INTEGER;
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS score DOUBLE PRECISION;
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS percentile DOUBLE PRECISION;
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS summary VARCHAR(1000);
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();

-- ============================================
-- VERIFICATION
-- ============================================
-- Check tables exist
SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';

-- Check jobs columns
SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'jobs';

-- Check candidates columns
SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'candidates';
