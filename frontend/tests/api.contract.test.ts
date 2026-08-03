import test from "node:test";
import assert from "node:assert/strict";

import {
  api,
  isEvaluationResult,
  normalizeRankJobCandidatesResponse,
  normalizeSupportedFormatsResponse,
} from "../src/services/api.ts";

test("normalizeSupportedFormatsResponse returns safe defaults for invalid payload", () => {
  const result = normalizeSupportedFormatsResponse(null);
  assert.deepEqual(result, { supported_formats: [], max_file_size_mb: 0 });
});

test("normalizeRankJobCandidatesResponse filters malformed ranking items", () => {
  const result = normalizeRankJobCandidatesResponse({
    message: "ok",
    rankings: [
      { candidate_id: 1, rank: 1, score: 9.5, percentile: 99.9 },
      { candidate_id: 0, rank: 2, score: 8.1 },
      { candidate_id: "bad", rank: 3, score: 7.4 },
    ],
  });

  assert.equal(result.message, "ok");
  assert.equal(result.rankings.length, 1);
  assert.deepEqual(result.rankings[0], {
    candidate_id: 1,
    rank: 1,
    score: 9.5,
    percentile: 99.9,
  });
});

test("isEvaluationResult validates required contract fields", () => {
  const valid = {
    candidate_id: 10,
    job_id: 20,
    skills_match: {},
    transferable_skills: {},
    experience_score: 7.2,
    experience_analysis: "Strong experience",
    risk_analysis: {},
    justification: {},
    interview_guidance: {},
    scores: { total: 7.2 },
    final_score: 7.2,
  };
  assert.equal(isEvaluationResult(valid), true);

  const invalid = {
    candidate_id: 10,
    job_id: 20,
    final_score: 7.2,
  };
  assert.equal(isEvaluationResult(invalid), false);
});

test("api.getSupportedFormats normalizes malformed response payload", async () => {
  const originalFetch = globalThis.fetch;
  const mockFetch: typeof fetch = async () =>
    new Response(JSON.stringify({ formats: [".pdf"] }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  globalThis.fetch = mockFetch;

  try {
    const result = await api.getSupportedFormats();
    assert.deepEqual(result, { supported_formats: [], max_file_size_mb: 0 });
  } finally {
    globalThis.fetch = originalFetch;
  }
});
