# Phase 2: Database + API Cleanup Plan

Date: May 10, 2026
Status: In progress

## 1) Scope

This plan covers:
- JSON-string to JSONB migration
- High-value indexes for current query patterns
- Safe incremental rollout with rollback steps

## 2) Current JSON-String Columns (Text Today)

### jobs
- `required_skills` (JSON array string)
- `optional_skills` (JSON array string)

### candidates
- `skills` (JSON array string)
- `experience_details` (JSON string/object/array)
- `education` (JSON string/object/array)
- `certifications` (JSON string/object/array)

### evaluations
- `matched_skills` (JSON array string)
- `missing_skills` (JSON array string)
- `transferable_skills` (JSON string/object)
- `experience_analysis` (currently text payload)
- `risks` (JSON string/object/array)
- `strengths` (JSON string/object/array)
- `weaknesses` (JSON string/object/array)
- `interview_focus` (JSON string/object/array)
- `suggested_questions` (JSON string/object/array)

## 3) Query/Index Hotspots (from services/api usage)

- `candidates.job_id` + `ORDER BY candidates.created_at DESC`
- `evaluations.candidate_id` + `ORDER BY evaluations.created_at DESC LIMIT 1`
- `rankings.job_id` + `ORDER BY rankings.rank`
- `rankings.candidate_id` + `ORDER BY rankings.created_at DESC`
- global list endpoints sort by `created_at DESC` for jobs/candidates

## 4) Migration Strategy (Incremental, Low Risk)

### Batch A (safest, highest impact)
1. Convert to JSONB:
   - `jobs.required_skills`
   - `jobs.optional_skills`
   - `candidates.skills`
2. Add indexes:
   - `idx_candidates_job_id_created_at` on `(job_id, created_at DESC)`
   - `idx_jobs_created_at` on `(created_at DESC)`
   - `idx_candidates_created_at` on `(created_at DESC)`

### Batch B
1. Convert to JSONB:
   - `candidates.experience_details`
   - `candidates.education`
   - `candidates.certifications`
2. Add indexes:
   - `idx_evaluations_candidate_created_at` on `(candidate_id, created_at DESC)`

### Batch C
1. Convert to JSONB:
   - `evaluations.matched_skills`
   - `evaluations.missing_skills`
   - `evaluations.transferable_skills`
   - `evaluations.risks`
   - `evaluations.strengths`
   - `evaluations.weaknesses`
   - `evaluations.interview_focus`
   - `evaluations.suggested_questions`
2. Optional keep as `TEXT` for now:
   - `evaluations.experience_analysis` (only migrate if we standardize structure)
3. Add indexes:
   - `idx_rankings_job_rank` on `(job_id, rank)`
   - `idx_rankings_candidate_created_at` on `(candidate_id, created_at DESC)`

## 5) Alembic Implementation Notes

- Use one Alembic revision per batch (A/B/C).
- Prefer `USING` cast with null-safe fallback:
  - `ALTER TABLE ... ALTER COLUMN ... TYPE JSONB USING CASE ... END`
- For malformed historical JSON:
  - fallback to `'[]'::jsonb` for array-like columns
  - fallback to `'{}'::jsonb` for object-like columns

## 6) Service/Model Changes Required per Batch

When a column moves to JSONB:
- SQLAlchemy model: switch `Text` to `JSON`/`JSONB` type.
- Service writes: remove `json.dumps(...)` and assign Python list/dict directly.
- API read helpers:
  - stop string parsing for migrated fields
  - keep compatibility helper for a short transition window if needed

## 7) Rollback Plan

Per batch downgrade:
- Drop newly added indexes.
- Convert JSONB back to `TEXT` with `::text`.
- Keep downgrade script deterministic; no destructive deletes.

## 8) Validation Checklist

After each batch:
- Existing list/get/evaluate/rank endpoints still return same response shape.
- No raw exception leaks introduced.
- Query behavior unchanged functionally.
- Frontend build passes.
- Migration applied and downgraded once in a non-prod DB.

## 9) Recommended Next Execution Order

1. Implement Batch A migration + minimal model/service updates.
2. Verify API behavior for jobs/candidates/rankings flows.
3. Merge Batch A.
4. Continue with Batch B and C in separate PRs.

## 10) Implementation Progress (May 10, 2026)

Completed in code:
- Batch A migration script created:
  - `migrations/20260510_phase2_batch_a_jsonb_and_indexes.sql`
- Batch A compatibility updates applied:
  - Models: `jobs.required_skills`, `jobs.optional_skills`, `candidates.skills` moved to JSONB types
  - Services: removed `json.dumps` for these fields
  - API safe-parse helpers now accept native list/dict values during mixed migration state

- Batch B migration script created:
  - `migrations/20260510_phase2_batch_b_candidate_jsonb.sql`
- Batch B compatibility updates applied:
  - Model: `candidates.experience_details`, `education`, `certifications` moved to JSONB types
  - Service: removed `json.dumps` for those fields

- Batch C migration script created:
  - `migrations/20260510_phase2_batch_c_evaluation_jsonb_and_ranking_indexes.sql`
- Batch C compatibility updates applied:
  - Model: evaluation JSON fields moved to JSONB types
  - Service: writes native structured values for evaluation JSON fields

Remaining before production rollout:
- Apply migration scripts in non-prod database environment.
- Run endpoint smoke tests against migrated DB.
- Confirm query plans/latency improvements from new indexes.

Execution note:
- May 10, 2026 (dev DB): Applied successfully
  - `20260510_phase2_batch_a_jsonb_and_indexes.sql`
  - `20260510_phase2_batch_b_candidate_jsonb.sql`
  - `20260510_phase2_batch_c_evaluation_jsonb_and_ranking_indexes.sql`
- Post-migration smoke tests passed:
  - create/analyze job
  - upload resume
  - evaluate candidate
  - rank candidates
  - rankings page load
