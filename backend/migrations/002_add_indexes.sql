-- Phase 2: Database Cleanup - Add Indexes
-- Migration: 002_add_indexes.sql
-- Created: 2026-05-14
-- Purpose: Add indexes for frequently queried columns to improve query performance

-- ============================================
-- CANDIDATES TABLE INDEXES
-- ============================================

-- Index for filtering candidates by job (most common query)
CREATE INDEX IF NOT EXISTS idx_candidates_job_id ON candidates(job_id);

-- Index for email lookups (resume matching)
CREATE INDEX IF NOT EXISTS idx_candidates_email ON candidates(email);

-- Index for parsing status filtering (batch operations)
CREATE INDEX IF NOT EXISTS idx_candidates_is_parsed ON candidates(is_parsed);

-- Composite index for job + parsed status (for evaluation workflows)
CREATE INDEX IF NOT EXISTS idx_candidates_job_parsed ON candidates(job_id, is_parsed);

-- ============================================
-- EVALUATIONS TABLE INDEXES
-- ============================================

-- Index for filtering evaluations by candidate
CREATE INDEX IF NOT EXISTS idx_evaluations_candidate_id ON evaluations(candidate_id);

-- Index for completion status filtering
CREATE INDEX IF NOT EXISTS idx_evaluations_is_complete ON evaluations(is_complete);

-- Composite index for candidate + completion (common query pattern)
CREATE INDEX IF NOT EXISTS idx_evaluations_candidate_complete ON evaluations(candidate_id, is_complete);

-- Index for final score sorting/ranking
CREATE INDEX IF NOT EXISTS idx_evaluations_final_score ON evaluations(final_score) WHERE final_score IS NOT NULL;

-- ============================================
-- RANKINGS TABLE INDEXES
-- ============================================

-- Index for filtering rankings by job
CREATE INDEX IF NOT EXISTS idx_rankings_job_id ON rankings(job_id);

-- Index for filtering rankings by candidate
CREATE INDEX IF NOT EXISTS idx_rankings_candidate_id ON rankings(candidate_id);

-- Composite index for job ranking queries (most important for ranking display)
CREATE INDEX IF NOT EXISTS idx_rankings_job_score ON rankings(job_id, score DESC);

-- Index for percentile lookups
CREATE INDEX IF NOT EXISTS idx_rankings_percentile ON rankings(percentile) WHERE percentile IS NOT NULL;

-- ============================================
-- TASKS TABLE INDEXES
-- ============================================

-- Index for status filtering (worker polling)
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);

-- Index for task type filtering
CREATE INDEX IF NOT EXISTS idx_tasks_task_type ON tasks(task_type);

-- Composite index for pending tasks by type (worker query pattern)
CREATE INDEX IF NOT EXISTS idx_tasks_type_status ON tasks(task_type, status);

-- Index for cleanup by created_at (retention policy)
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);

-- ============================================
-- JOBS TABLE INDEXES
-- ============================================

-- Index for analyzed status filtering
CREATE INDEX IF NOT EXISTS idx_jobs_is_analyzed ON jobs(is_analyzed);

-- Composite index for analysis status + creation (for dashboard queries)
CREATE INDEX IF NOT EXISTS idx_jobs_analyzed_created ON jobs(is_analyzed, created_at DESC);

-- ============================================
-- ANALYZE TABLES (update statistics)
-- ============================================

ANALYZE candidates;
ANALYZE evaluations;
ANALYZE rankings;
ANALYZE tasks;
ANALYZE jobs;

-- ============================================
-- VERIFICATION QUERY (optional)
-- ============================================

-- Check indexes created (run separately if needed)
-- SELECT indexname FROM pg_indexes WHERE tablename = 'candidates';
