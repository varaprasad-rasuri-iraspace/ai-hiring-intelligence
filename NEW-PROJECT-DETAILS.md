---

## 17. Phase 7: Observability (COMPLETED - May 14, 2026)

Goal: Detect issues early, debug quickly, monitor system health.

**Approach:** Minimal - use Render platform logs (no external service needed).

### What's Implemented

**Request ID Middleware:**
- `backend/app/middleware/logging.py` - Adds unique request ID to every request
- Logs: request_id, method, path, status_code, duration_ms, client_ip
- JSON format for structured logging
- Response header: `X-Request-ID` for client correlation

**Health Check Endpoints:**
- `backend/app/api/health.py` - Comprehensive health checks
- `GET /health` - Basic health check
- `GET /health/detailed` - Component status (API, DB, LLM, queue)
- `GET /health/ready` - Kubernetes-style readiness check
- `GET /health/live` - Kubernetes-style liveness check

**Integration:**
- Middleware added to `app/main.py` (before CORS)
- Health router included in `app/api/__init__.py`
- All existing logs now include `request_id` for tracing

### How to Test

```cmd
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

```cmd
curl http://localhost:8000/health
curl http://localhost:8000/health/detailed
```

**Check Response Headers:**
```cmd
curl -I http://localhost:8000/health
# Should show: X-Request-ID: <uuid>
```

### Log Output Example

```json
{
  "event": "request_completed",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "method": "GET",
  "path": "/jobs/",
  "status_code": 200,
  "duration_ms": 15.23,
  "client_ip": "127.0.0.1"
}
```

### Next Steps for Phase 7

- [ ] Verify logs on Render dashboard
- [ ] Add alerts for error spikes (Render)
- [ ] Consider Axiom (500K events free) for long-term log retention
- [ ] Add Sentry later if needed (free tier: 5K events/month)

---

## 18. Phase 4: File Storage (COMPLETED - June 20, 2026)

Goal: Move resume uploads from local disk to cloud storage so resume files
survive Render redeploys and can be served from multiple app instances.

### What's Implemented

**Backend service:**
- `backend/app/services/resume_storage_service.py` - `ResumeStorageService`
  with three operational modes:
  - `supabase` - Supabase Storage via S3-compatible API (recommended)
  - `s3` - any other S3-compatible bucket (R2, DO Spaces, MinIO, ...)
  - `local` - local-disk fallback under `UPLOAD_DIR` (dev / Render ephemeral
    disk only - resumes are LOST on every redeploy if you stay on this)
- `store_resume()` writes the upload to the configured backend.
- `materialize_resume()` fetches from S3 to a temp file for the parser, or
  returns the original path when local.
- `delete()` best-effort cleanup on failure.

**Upload route wiring (`backend/app/api/resumes.py`):**
- Upload route already calls `ResumeStorageService.store_resume()`.
- Worker (`scripts/run_worker.py`) calls
  `ResumeStorageService.materialize_resume()` via `_run_resume_parsing`.
- Each `resumes` row now records which backend was used (`storage_backend`).

**Schema (`backend/migrations/20260620_phase4_storage_backend.sql`):**
- Adds nullable `storage_backend VARCHAR(20)` column.
- Back-fills existing rows to `'local'`.
- Promotes to NOT NULL with server default `'local'`.
- Adds `idx_resumes_storage_backend` index.

**Model (`backend/app/models/resume.py`):**
- `Resume.storage_backend: Mapped[str]` with server-side default `"local"`.

**Configuration (`backend/.env.example`, `backend/app/config.py`):**
- All `RESUME_STORAGE_*` keys are now documented with a Supabase Storage
  setup guide. The service detects the Supabase endpoint pattern
  (`/storage/v1/s3` on `supabase.co`) and reports `storage_backend =
  "supabase"`.

**Tests:**
- `backend/tests/test_resume_storage_service.py` (new) - 11 tests covering:
  unconfigured / supabase / s3 backend detection, missing-credentials guard,
  local + S3 store / materialize / delete paths, `ClientError` -> `StorageError`
  translation, and best-effort S3 delete.
- `backend/tests/test_resume_upload_async.py` (updated) - adds two assertions:
  the upload route persists `storage_backend="supabase"` when storage is
  configured, and `"local"` when not.

### Setup Guide (Supabase Storage)

1. **Create a bucket**
   - Supabase Dashboard -> Storage -> **New bucket**
   - Name: `resumes`
   - Public: **off** (private bucket, accessed only by the backend)

2. **Create an S3 access key**
   - Storage -> Settings -> **S3 Access Keys** -> **Generate New Key**
   - Save the `access_key_id` and `secret_access_key` - Supabase only
     shows the secret once.

3. **Fill in the env vars** (`backend/.env` locally and Render dashboard):

   ```env
   RESUME_STORAGE_ENDPOINT_URL=https://YOUR_PROJECT_REF.supabase.co/storage/v1/s3
   RESUME_STORAGE_BUCKET=resumes
   RESUME_STORAGE_ACCESS_KEY_ID=your-s3-access-key-id
   RESUME_STORAGE_SECRET_ACCESS_KEY=your-s3-secret-access-key
   RESUME_STORAGE_REGION=us-east-1
   RESUME_STORAGE_FORCE_PATH_STYLE=true
   ```

4. **Run the migration** on the production database:

   ```sql
   -- 20260620_phase4_storage_backend.sql
   ALTER TABLE resumes ADD COLUMN IF NOT EXISTS storage_backend VARCHAR(20) NULL;
   UPDATE resumes SET storage_backend = 'local' WHERE storage_backend IS NULL;
   ALTER TABLE resumes ALTER COLUMN storage_backend SET DEFAULT 'local';
   ALTER TABLE resumes ALTER COLUMN storage_backend SET NOT NULL;
   CREATE INDEX IF NOT EXISTS idx_resumes_storage_backend ON resumes (storage_backend);
   ```

5. **Smoke test:**
   ```bash
   curl -X POST "https://ai-hiring-api.onrender.com/resumes/upload?job_id=1" \
        -F "file=@/path/to/test.pdf"
   ```
   Then in Supabase Dashboard -> Storage -> `resumes` bucket, you should
   see the new object. The `resumes.storage_backend` row should be `"supabase"`.

### Why This Matters

- Render's filesystem is **ephemeral** - any resume uploaded before this
  change can vanish on the next deploy. Supabase Storage is durable.
- Multiple Render instances can now share the same resume files.
- `storage_backend` column lets you audit which rows are still on the
  ephemeral local disk vs. durable cloud storage, so you can migrate them.

### Next Steps for Phase 4

- [ ] Backfill: one-off script to re-upload any rows where
      `storage_backend='local'` to Supabase.
- [ ] Retention policy: delete `resumes` + S3 objects older than N days
      via `TaskService.cleanup_old_terminal_tasks` (extend it).
- [ ] Optional: switch bucket policy to "signed URL" for time-limited
      download links (only needed if you ever want a "preview resume" UI).

---

## 19. Phase 8: UX Improvements (Pending)

Goal: Improve usability for hiring teams.

**What's needed:**
- [ ] Replace `alert()` with in-app notifications
- [ ] Add task-level progress indicators
- [ ] Better filtering/search for jobs/candidates
- [ ] Evaluation history per candidate