// Type definitions for the frontend

export interface Job {
  id: number;
  title: string;
  description: string;
  role: string | null;
  required_skills: string[];
  optional_skills: string[];
  experience_level: string | null;
  seniority: string | null;
  domain: string | null;
  is_analyzed: boolean;
  created_at: string;
}

export interface JDAnalysisResult {
  role: string | null;
  required_skills: string[];
  optional_skills: string[];
  experience_level: string | null;
  seniority: string | null;
  domain: string | null;
}

export interface JobAnalyzedResponse {
  job: Job;
  analysis: JDAnalysisResult;
}

export interface Candidate {
  id: number;
  job_id: number;
  name: string | null;
  email: string | null;
  phone: string | null;
  skills: string[];
  years_experience: number | null;
  is_parsed: boolean;
  parsing_confidence: number | null;
  created_at: string;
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
  scores: ScoreBreakdown;
  final_score: number;
}

export interface SkillsMatchResult {
  matched_skills: string[];
  missing_skills: string[];
  match_percentage: number;
  match_quality: string;
}

export interface TransferableSkillItem {
  from_skill: string;
  to_skill: string;
  transferability_score: number;
  explanation: string;
}

export interface TransferableSkillsResult {
  skills: TransferableSkillItem[];
  total_transferable: number;
  overall_transferability_score: number;
}

export interface RiskItem {
  risk_type: string;
  severity: string;
  description: string;
  evidence: string | null;
}

export interface RiskAnalysisResult {
  risks: RiskItem[];
  risk_score: number;
  overall_assessment: string;
  hiring_recommendation: string;
}

export interface StrengthItem {
  category: string;
  description: string;
  evidence: string | null;
}

export interface WeaknessItem {
  category: string;
  description: string;
  evidence: string | null;
}

export interface JustificationResult {
  strengths: StrengthItem[];
  weaknesses: WeaknessItem[];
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

export interface ScoreBreakdown {
  skills: number;
  experience: number;
  project: number;
  transferable: number;
  domain: number;
  risk_penalty: number;
  total: number;
}

export interface RankingResponse {
  rank: number;
  candidate_id: number;
  candidate_name: string | null;
  score: number;
  percentile: number | null;
  strengths: string[];
  missing_skills: string[];
  risks: string[];
  interview_focus: string[];
  summary: string | null;
  created_at: string;
}

export interface RankingListResponse {
  job_id: number;
  job_title: string;
  total_candidates: number;
  rankings: RankingResponse[];
}
