// API service for backend communication

import { getAuthHeaders } from "@/lib/supabase";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Helper to get headers with auth
function getHeaders(): Record<string, string> {
  return {
    "Content-Type": "application/json",
    ...getAuthHeaders(),
  };
}

// --- Types ---

export interface ApiError {
  detail: string;
}

export interface Job {
  id: number;
  title: string;
  description: string;
  role?: string;
  required_skills?: string[];
  optional_skills?: string[];
  experience_level?: string;
  seniority?: string;
  domain?: string;
  is_analyzed: boolean;
  created_at: string;
}

export interface JobAnalyzedResponse {
  job: Job;
  analysis?: {
    role: string;
    required_skills: string[];
    optional_skills: string[];
    experience_level: string;
    seniority: string;
    domain: string;
  };
}

export interface Candidate {
  id: number;
  job_id: number;
  name?: string;
  email?: string;
  phone?: string;
  skills?: string[];
  years_experience?: number;
  is_parsed?: boolean;
  parsing_confidence?: number;
  created_at: string;
}

export interface Ranking {
  rank?: number;
  candidate_id: number;
  candidate_name?: string;
  score: number;
  percentile?: number;
  strengths?: string[];
  weaknesses?: string[];
  missing_skills?: string[];
  transferable_skills?: string[];
  risks?: string[];
  interview_focus?: string[];
  summary?: string;
  recommendation?: string;
  created_at: string;
}

export interface RankingListResponse {
  job_id: number;
  job_title: string;
  total_candidates: number;
  rankings: Ranking[];
}

export interface SupportedFormatsResponse {
  supported_formats: string[];
  max_file_size_mb: number;
}

export interface SkillsMatchResult {
  matched_skills: string[];
  missing_skills: string[];
  match_percentage: number;
  match_quality: string;
}

export interface TransferableSkill {
  from_skill: string;
  to_skill: string;
  transferability_score: number;
  explanation: string;
}

export interface TransferableSkillsResult {
  skills: TransferableSkill[];
  total_transferable: number;
  overall_transferability_score: number;
}

export interface RiskItem {
  risk_type: string;
  severity: string;
  description: string;
  evidence?: string;
}

export interface RiskAnalysisResult {
  risks: RiskItem[];
  risk_score: number;
  overall_assessment: string;
  hiring_recommendation: string;
}

export interface StrengthWeakness {
  category: string;
  description: string;
  evidence?: string;
}

export interface JustificationResult {
  strengths: StrengthWeakness[];
  weaknesses: StrengthWeakness[];
  reasoning: string;
  summary: string;
  recommendation: string;
}

export interface InterviewFocusItem {
  topic: string;
  reason: string;
  questions: string[];
  priority: string;
}

export interface InterviewGuidanceResult {
  focus_areas: InterviewFocusItem[];
  overall_guidance: string;
  estimated_interview_rounds: number;
}

export interface EvaluationResult {
  candidate_id: number;
  job_id: number;
  skills_match: SkillsMatchResult;
  transferable_skills: TransferableSkillsResult;
  experience_score: number;
  experience_analysis: string;
  risk_analysis: RiskAnalysisResult;
  justification: JustificationResult;
  interview_guidance: InterviewGuidanceResult;
  scores: Record<string, number>;
  final_score: number;
  ai_degraded?: boolean;
  degraded_agents?: string[];
}

export interface RankSummaryItem {
  candidate_id: number;
  rank: number;
  score: number;
  percentile?: number;
}

export interface RankJobCandidatesResponse {
  message: string;
  rankings: RankSummaryItem[];
}

export interface TaskEnqueueResponse {
  task_id: number;
  status: string;
  message: string;
}

export interface TaskStatusResponse {
  id: number;
  task_type: string;
  status: "pending" | "running" | "completed" | "failed";
  payload?: Record<string, unknown> | null;
  result?: Record<string, unknown> | null;
  error?: string | null;
  attempts: number;
  created_at: string;
  updated_at: string;
}

export interface QueueHealthResponse {
  configured: boolean;
  available: boolean;
  message: string;
  resume_queue_length?: number | null;
  evaluate_queue_length?: number | null;
  ranking_queue_length?: number | null;
  worker_task_timeout_seconds: number;
  worker_max_attempts: number;
  task_retention_days: number;
}

export interface ResumeUploadResponse {
  candidate_id: number;
  task_id: number;
  status: string;
  message: string;
}

export async function waitForTaskCompletion(
  taskId: number,
  options?: { intervalMs?: number; timeoutMs?: number }
): Promise<TaskStatusResponse & { timed_out: boolean }> {
  const intervalMs = options?.intervalMs ?? 5000;
  const timeoutMs = options?.timeoutMs ?? 60000;
  const startedAt = Date.now();

  while (true) {
    const status = await api.getTaskStatus(taskId);
    if (status.status === "completed" || status.status === "failed") {
      return { ...status, timed_out: false };
    }

    if (Date.now() - startedAt > timeoutMs) {
      return { ...status, timed_out: true };
    }

    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }
}

// --- Helpers ---
export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export function normalizeSupportedFormatsResponse(data: unknown): SupportedFormatsResponse {
  if (!isRecord(data)) {
    return { supported_formats: [], max_file_size_mb: 0 };
  }

  const rawFormats = data.supported_formats;
  const supported_formats = Array.isArray(rawFormats)
    ? rawFormats.filter((item): item is string => typeof item === "string")
    : [];
  const max_file_size_mb = typeof data.max_file_size_mb === "number" ? data.max_file_size_mb : 0;

  return { supported_formats, max_file_size_mb };
}

export function normalizeRankJobCandidatesResponse(data: unknown): RankJobCandidatesResponse {
  if (!isRecord(data)) {
    return { message: "Ranking completed", rankings: [] };
  }

  const message = typeof data.message === "string" ? data.message : "Ranking completed";
  const rawRankings = Array.isArray(data.rankings) ? data.rankings : [];
  const rankings: RankSummaryItem[] = rawRankings
    .filter(isRecord)
    .map((item) => ({
      candidate_id: typeof item.candidate_id === "number" ? item.candidate_id : 0,
      rank: typeof item.rank === "number" ? item.rank : 0,
      score: typeof item.score === "number" ? item.score : 0,
      percentile: typeof item.percentile === "number" ? item.percentile : undefined,
    }))
    .filter((item) => item.candidate_id > 0);

  return { message, rankings };
}

export function isEvaluationResult(data: unknown): data is EvaluationResult {
  return (
    isRecord(data) &&
    typeof data.candidate_id === "number" &&
    typeof data.job_id === "number" &&
    isRecord(data.scores) &&
    typeof data.final_score === "number" &&
    isRecord(data.skills_match) &&
    isRecord(data.transferable_skills) &&
    typeof data.experience_score === "number" &&
    typeof data.experience_analysis === "string" &&
    isRecord(data.risk_analysis) &&
    isRecord(data.justification) &&
    isRecord(data.interview_guidance)
  );
}

export async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    // Try to parse error details safely
    let errorMessage = `Request failed with status ${response.status}`;
    try {
      const errorData = await response.json();
      if (errorData.detail) {
        errorMessage = errorData.detail;
      } else if (errorData.message) {
        errorMessage = errorData.message;
      }
    } catch {
      // If JSON parsing fails, use status text
      errorMessage = response.statusText || errorMessage;
    }
    throw new Error(errorMessage);
  }

  // Safely parse JSON response
  try {
    return await response.json() as Promise<T>;
  } catch (parseError) {
    console.error("Failed to parse API response as JSON:", parseError);
    throw new Error("Invalid response format from server");
  }
}

// --- API ---

export const api = {
  // Jobs
  async createJob(title: string, description: string): Promise<JobAnalyzedResponse> {
    const response = await fetch(`${API_BASE_URL}/jobs/analyze`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ title, description }),
    });
    return handleResponse<JobAnalyzedResponse>(response);
  },

  async listJobs(limit = 100, offset = 0): Promise<Job[]> {
    try {
      const response = await fetch(`${API_BASE_URL}/jobs/?limit=${limit}&offset=${offset}`, {
        headers: getHeaders(),
      });
      if (!response.ok) {
        console.warn(`listJobs API error: ${response.status}`);
        return [];
      }
      return await response.json();
    } catch (error) {
      console.warn("listJobs fetch failed:", error);
      return [];
    }
  },

  async getJob(jobId: number): Promise<Job> {
    try {
      const response = await fetch(`${API_BASE_URL}/jobs/${jobId}`, {
        headers: getHeaders(),
      });
      return await handleResponse<Job>(response);
    } catch {
      throw new Error("Failed to load job");
    }
  },

  async deleteJob(jobId: number): Promise<{ message: string }> {
    const response = await fetch(`${API_BASE_URL}/jobs/${jobId}`, {
      method: "DELETE",
      headers: getHeaders(),
    });
    return handleResponse<{ message: string }>(response);
  },

  // Resumes
  async uploadResume(jobId: number, file: File): Promise<ResumeUploadResponse> {
    const formData = new FormData();
    formData.append("file", file);
    const response = await fetch(`${API_BASE_URL}/resumes/upload?job_id=${jobId}`, {
      method: "POST",
      body: formData,
    });
    return handleResponse<ResumeUploadResponse>(response);
  },

  async getSupportedFormats(): Promise<SupportedFormatsResponse> {
    const response = await fetch(`${API_BASE_URL}/resumes/supported-formats`);
    const data = await handleResponse<unknown>(response);
    return normalizeSupportedFormatsResponse(data);
  },

  // Candidates
  async listAllCandidates(limit = 100, offset = 0): Promise<Candidate[]> {
    try {
      const response = await fetch(`${API_BASE_URL}/candidates/?limit=${limit}&offset=${offset}`);
      if (!response.ok) {
        console.warn(`listAllCandidates API error: ${response.status}`);
        return [];
      }
      return await response.json();
    } catch (error) {
      console.warn("listAllCandidates fetch failed:", error);
      return [];
    }
  },

  async listCandidatesByJob(jobId: number): Promise<Candidate[]> {
    try {
      const response = await fetch(`${API_BASE_URL}/candidates/job/${jobId}`);
      if (!response.ok) {
        return [];
      }
      return await response.json();
    } catch {
      return [];
    }
  },

  async getCandidate(candidateId: number): Promise<Candidate> {
    try {
      const response = await fetch(`${API_BASE_URL}/candidates/${candidateId}`);
      return await handleResponse<Candidate>(response);
    } catch {
      throw new Error("Failed to load candidate");
    }
  },

  async evaluateCandidate(candidateId: number): Promise<TaskEnqueueResponse> {
    const response = await fetch(`${API_BASE_URL}/candidates/${candidateId}/evaluate`, {
      method: "POST",
    });
    return handleResponse<TaskEnqueueResponse>(response);
  },

  async getTaskStatus(taskId: number): Promise<TaskStatusResponse> {
    const response = await fetch(`${API_BASE_URL}/tasks/${taskId}`);
    return handleResponse<TaskStatusResponse>(response);
  },

  async getQueueHealth(): Promise<QueueHealthResponse> {
    const response = await fetch(`${API_BASE_URL}/tasks/health`);
    return handleResponse<QueueHealthResponse>(response);
  },

  async deleteCandidate(candidateId: number): Promise<{ message: string }> {
    const response = await fetch(`${API_BASE_URL}/candidates/${candidateId}`, {
      method: "DELETE",
    });
    return handleResponse<{ message: string }>(response);
  },

  // Rankings
  async getJobRankings(jobId: number): Promise<RankingListResponse> {
    try {
      const response = await fetch(`${API_BASE_URL}/rankings/job/${jobId}`);
      if (!response.ok) {
        return { job_id: jobId, job_title: "", total_candidates: 0, rankings: [] };
      }
      return await response.json();
    } catch {
      return { job_id: jobId, job_title: "", total_candidates: 0, rankings: [] };
    }
  },

  async rankJobCandidates(jobId: number): Promise<TaskEnqueueResponse> {
    const response = await fetch(`${API_BASE_URL}/rankings/job/${jobId}/rank`, {
      method: "POST",
    });
    return handleResponse<TaskEnqueueResponse>(response);
  },

  async getCandidateRanking(candidateId: number): Promise<Ranking> {
    const response = await fetch(`${API_BASE_URL}/rankings/${candidateId}`);
    return handleResponse<Ranking>(response);
  },
};
