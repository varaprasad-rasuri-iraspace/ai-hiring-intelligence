"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { api, waitForTaskCompletion, type Job, type Ranking } from "@/services/api";
import { useNotifications } from "@/components/notifications";
import { TaskProgressBanner } from "@/components/task-progress-banner";

export default function RankingsPage() {
  const router = useRouter();
  const params = useParams();
  const jobId = Number(params.id);
  const { success, error: notifyError } = useNotifications();

  const [job, setJob] = useState<Job | null>(null);
  const [rankings, setRankings] = useState<Ranking[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [ranking, setRanking] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  useEffect(() => {
    loadJob();
    loadRankings();
  }, [jobId]);

  const loadJob = async () => {
    try {
      const data = await api.getJob(jobId);
      setJob(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load job");
    }
  };

  const loadRankings = async () => {
    try {
      const data = await api.getJobRankings(jobId);
      setRankings(data?.rankings || []);
    } catch (err) {
      console.error("Failed to load rankings:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleRerank = async () => {
    setRanking(true);
    setStatusMessage("Queueing ranking task...");
    try {
      const task = await api.rankJobCandidates(jobId);
      success(`Ranking queued as task #${task.task_id}`, "Ranking queued");
      setStatusMessage(`Task #${task.task_id} queued. Checking status in the background...`);
      void (async () => {
        const finalTask = await waitForTaskCompletion(task.task_id, { timeoutMs: 60000 });
        if (finalTask.timed_out) {
          notifyError(`Task #${task.task_id} is still processing. Refresh later to check progress.`, "Ranking still processing");
          setStatusMessage(`Task #${task.task_id} is still processing. Refresh later to check progress.`);
          return;
        }
        if (finalTask.status === "completed") {
          success(`Task #${task.task_id} completed successfully.`, "Ranking complete");
          setStatusMessage(`Task #${task.task_id} completed.`);
          await loadRankings();
          return;
        }
        notifyError(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`, "Ranking failed");
        setStatusMessage(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`);
        await loadRankings();
      })();
    } catch (err) {
      notifyError(err instanceof Error ? err.message : "Failed to rank candidates", "Ranking failed");
      setStatusMessage(null);
    } finally {
      setRanking(false);
    }
  };

  const getScoreColor = (score: number) => {
    if (score >= 8) return "text-green-600 bg-green-100";
    if (score >= 6) return "text-blue-600 bg-blue-100";
    if (score >= 4) return "text-yellow-600 bg-yellow-100";
    return "text-red-600 bg-red-100";
  };

  const getGrade = (score: number) => {
    if (score >= 9) return "A+";
    if (score >= 8.5) return "A";
    if (score >= 8) return "A-";
    if (score >= 7.5) return "B+";
    if (score >= 7) return "B";
    if (score >= 6.5) return "B-";
    if (score >= 6) return "C+";
    if (score >= 5.5) return "C";
    if (score >= 5) return "C-";
    if (score >= 4) return "D";
    return "F";
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading rankings...</p>
        </div>
      </div>
    );
  }

  if (error || !job) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-600">{error || "Job not found"}</p>
          <button
            onClick={() => router.push("/")}
            className="mt-4 text-blue-600 hover:underline"
          >
            Go back home
          </button>
        </div>
      </div>
    );
  }

  return (
    <main className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <button
                onClick={() => router.push(`/jobs/${jobId}`)}
                className="text-gray-600 hover:text-gray-900"
              >
                <svg
                  className="w-6 h-6"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M15 19l-7-7 7-7"
                  />
                </svg>
              </button>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Candidate Rankings</h1>
                <p className="text-sm text-gray-500">{job.title}</p>
              </div>
            </div>
            <div className="flex gap-3">
              <button
                onClick={() => router.push(`/jobs/${jobId}/candidates`)}
                className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition"
              >
                Manage Candidates
              </button>
              <button
                onClick={handleRerank}
                disabled={ranking}
                className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition disabled:opacity-50"
              >
                {ranking ? "Ranking..." : "Re-Rank"}
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 py-8">
        <TaskProgressBanner message={statusMessage} />
        {rankings.length === 0 ? (
          <div className="bg-white rounded-xl shadow-sm p-8 text-center">
            <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg
                className="w-8 h-8 text-gray-400"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                />
              </svg>
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">No Rankings Yet</h3>
            <p className="text-gray-500 mb-6">
              Evaluate candidates to see their rankings here
            </p>
            <button
              onClick={() => router.push(`/jobs/${jobId}/candidates`)}
              className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
            >
              Go to Candidates
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            {rankings.map((ranking, index) => (
              <div
                key={ranking.candidate_id}
                className="bg-white rounded-xl shadow-sm p-6"
              >
                <div className="flex items-start gap-6">
                  {/* Rank Badge */}
                  <div className="flex flex-col items-center">
                    <div className={`w-12 h-12 rounded-full flex items-center justify-center text-lg font-bold ${
                      index === 0 ? "bg-yellow-100 text-yellow-700" :
                      index === 1 ? "bg-gray-200 text-gray-700" :
                      index === 2 ? "bg-orange-100 text-orange-700" :
                      "bg-gray-100 text-gray-600"
                    }`}>
                      #{ranking.rank}
                    </div>
                  </div>

                  {/* Candidate Info */}
                  <div className="flex-1">
                    <div className="flex items-center justify-between mb-3">
                      <div>
                        <h3 className="font-semibold text-gray-900 text-lg">
                          {ranking.candidate_name || "Unknown Candidate"}
                        </h3>
                        {ranking.summary && (
                          <p className="text-sm text-gray-500 mt-1">{ranking.summary}</p>
                        )}
                      </div>
                      <div className="flex items-center gap-4">
                        {/* Score */}
                        <div className="text-right">
                          <div className={`px-4 py-2 rounded-lg font-bold text-xl ${getScoreColor(ranking.score)}`}>
                            {ranking.score.toFixed(1)}/10
                          </div>
                          <div className="text-xs text-gray-500 mt-1">
                            Grade: {getGrade(ranking.score)}
                            {ranking.percentile !== null && ranking.percentile !== undefined && ` • ${ranking.percentile}th percentile`}
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Score Breakdown */}
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
                      {/* Strengths */}
                      {ranking.strengths && ranking.strengths.length > 0 && (
                        <div className="bg-green-50 rounded-lg p-4">
                          <h4 className="text-sm font-semibold text-green-700 mb-2">Strengths</h4>
                          <ul className="text-sm text-green-600 space-y-1">
                            {ranking.strengths.slice(0, 3).map((strength, i) => (
                              <li key={i} className="flex items-start gap-2">
                                <span className="text-green-500">✓</span>
                                <span>{strength}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Missing Skills */}
                      {ranking.missing_skills && ranking.missing_skills.length > 0 && (
                        <div className="bg-orange-50 rounded-lg p-4">
                          <h4 className="text-sm font-semibold text-orange-700 mb-2">Missing Skills</h4>
                          <div className="flex flex-wrap gap-1">
                            {ranking.missing_skills.slice(0, 5).map((skill, i) => (
                              <span
                                key={i}
                                className="px-2 py-0.5 bg-orange-100 text-orange-700 text-xs rounded"
                              >
                                {skill}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Risks */}
                      {ranking.risks && ranking.risks.length > 0 && (
                        <div className="bg-red-50 rounded-lg p-4">
                          <h4 className="text-sm font-semibold text-red-700 mb-2">Concerns</h4>
                          <ul className="text-sm text-red-600 space-y-1">
                            {ranking.risks.slice(0, 3).map((risk, i) => (
                              <li key={i} className="flex items-start gap-2">
                                <span className="text-red-500">!</span>
                                <span>{risk}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>

                    {/* Interview Focus */}
                    {ranking.interview_focus && ranking.interview_focus.length > 0 && (
                      <div className="mt-4 bg-blue-50 rounded-lg p-4">
                        <h4 className="text-sm font-semibold text-blue-700 mb-2">Interview Focus Areas</h4>
                        <div className="flex flex-wrap gap-2">
                          {ranking.interview_focus.map((focus, i) => (
                            <span
                              key={i}
                              className="px-3 py-1 bg-blue-100 text-blue-700 text-sm rounded-full"
                            >
                              {focus}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
