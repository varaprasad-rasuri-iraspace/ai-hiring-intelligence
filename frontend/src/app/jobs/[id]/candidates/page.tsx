"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { api, waitForTaskCompletion, type Job, type Candidate } from "@/services/api";
import { useNotifications } from "@/components/notifications";
import { TaskProgressBanner } from "@/components/task-progress-banner";

export default function CandidatesPage() {
  const router = useRouter();
  const params = useParams();
  const jobId = Number(params.id);
  const { success, error: notifyError } = useNotifications();

  const [job, setJob] = useState<Job | null>(null);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploadingResume, setUploadingResume] = useState(false);
  const [evaluatingId, setEvaluatingId] = useState<number | null>(null);
  const [evaluatingAll, setEvaluatingAll] = useState(false);
  const [taskStatusMessage, setTaskStatusMessage] = useState<string | null>(null);

  useEffect(() => {
    loadJob();
    loadCandidates();
  }, [jobId]);

  const loadJob = async () => {
    try {
      const data = await api.getJob(jobId);
      setJob(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load job");
    }
  };

  const loadCandidates = async () => {
    try {
      const data = await api.listCandidatesByJob(jobId);
      setCandidates(data || []);
    } catch (err) {
      console.error("Failed to load candidates:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadingResume(true);
    setTaskStatusMessage("Queueing resume parsing task...");
    try {
      const task = await api.uploadResume(jobId, file);
      success(`Resume queued as task #${task.task_id}`, "Upload queued");
      setTaskStatusMessage(`Task #${task.task_id} queued. Checking status in the background...`);
      void (async () => {
        const finalTask = await waitForTaskCompletion(task.task_id, { timeoutMs: 60000 });
        if (finalTask.timed_out) {
          notifyError(`Task #${task.task_id} is still processing. Refresh later to check progress.`, "Resume still processing");
          setTaskStatusMessage(`Task #${task.task_id} is still processing. Refresh later to check progress.`);
          return;
        }
        if (finalTask.status === "completed") {
          success(`Task #${task.task_id} completed successfully.`, "Resume parsed");
          setTaskStatusMessage(`Task #${task.task_id} completed.`);
          await loadCandidates();
          return;
        }
        notifyError(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`, "Resume parsing failed");
        setTaskStatusMessage(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`);
        await loadCandidates();
      })();
    } catch (err) {
      notifyError(err instanceof Error ? err.message : "Failed to upload resume", "Upload failed");
      setTaskStatusMessage(null);
    } finally {
      setUploadingResume(false);
    }
  };

  const handleEvaluateCandidate = async (candidateId: number) => {
    setEvaluatingId(candidateId);
    setTaskStatusMessage("Queueing evaluation task...");
    try {
      const task = await api.evaluateCandidate(candidateId);
      success(`Evaluation queued as task #${task.task_id}`, "Evaluation queued");
      setTaskStatusMessage(`Task #${task.task_id} queued. Checking status in the background...`);
      void (async () => {
        const finalTask = await waitForTaskCompletion(task.task_id, { timeoutMs: 60000 });
        if (finalTask.timed_out) {
          notifyError(`Task #${task.task_id} is still processing. Refresh later to check progress.`, "Evaluation still processing");
          setTaskStatusMessage(`Task #${task.task_id} is still processing. Refresh later to check progress.`);
          return;
        }
        if (finalTask.status === "completed") {
          success(`Task #${task.task_id} completed successfully.`, "Evaluation complete");
          setTaskStatusMessage(`Task #${task.task_id} completed.`);
          await loadCandidates();
          return;
        }
        notifyError(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`, "Evaluation failed");
        setTaskStatusMessage(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`);
        await loadCandidates();
      })();
    } catch (err) {
      notifyError(err instanceof Error ? err.message : "Failed to evaluate candidate", "Evaluation failed");
      setTaskStatusMessage(null);
    } finally {
      setEvaluatingId(null);
    }
  };

  const handleEvaluateAll = async () => {
    setEvaluatingAll(true);
    setTaskStatusMessage("Queueing candidate evaluations...");
    let successCount = 0;
    let failCount = 0;

    for (const candidate of candidates) {
      try {
        await api.evaluateCandidate(candidate.id);
        successCount++;
      } catch {
        failCount++;
      }
    }

    if (failCount === 0) {
      success(`Queued evaluation for ${successCount} candidates!`, "Batch queued");
    } else {
      notifyError(`Queued ${successCount} candidates, ${failCount} failed to queue.`, "Batch queue partial");
    }

    setEvaluatingAll(false);
    setTaskStatusMessage(
      failCount === 0
        ? `Queued ${successCount} candidate evaluations. Processing will continue in the background.`
        : `Queued ${successCount} candidates, ${failCount} failed to queue.`
    );
    loadCandidates();
  };

  const handleRankCandidates = async () => {
    try {
      await api.rankJobCandidates(jobId);
      success(`Ranked ${candidates.length} candidates successfully!`, "Ranking queued");
      router.push(`/jobs/${jobId}/rankings`);
    } catch (err) {
      notifyError(err instanceof Error ? err.message : "Failed to rank candidates", "Ranking failed");
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading candidates...</p>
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
                <h1 className="text-2xl font-bold text-gray-900">Candidates</h1>
                <p className="text-sm text-gray-500">{job.title}</p>
              </div>
            </div>
            <div className="flex gap-3">
              <button
                onClick={handleRankCandidates}
                disabled={candidates.length === 0}
                className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition disabled:opacity-50"
              >
                Rank Candidates
              </button>
              <label className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition cursor-pointer">
                {uploadingResume ? "Uploading..." : "Upload Resume"}
                <input
                  type="file"
                  accept=".pdf,.docx,.doc"
                  onChange={handleFileUpload}
                  disabled={uploadingResume}
                  className="hidden"
                />
              </label>
            </div>
          </div>
        </div>
      </header>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Actions Bar */}
        {candidates.length > 0 && (
          <div className="mb-6 flex items-center justify-between">
            <p className="text-sm text-gray-600">
              {candidates.length} candidate{candidates.length !== 1 ? "s" : ""}
            </p>
            <button
              onClick={handleEvaluateAll}
              disabled={evaluatingAll}
              className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition disabled:opacity-50"
            >
              {evaluatingAll ? "Evaluating..." : "Evaluate All Candidates"}
            </button>
          </div>
        )}
        <TaskProgressBanner message={taskStatusMessage} />

        {/* Candidates List */}
        {candidates.length === 0 ? (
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
                  d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
                />
              </svg>
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">No Candidates Yet</h3>
            <p className="text-gray-500 mb-6">Upload resumes to evaluate candidates for this job</p>
            <label className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition cursor-pointer">
              {uploadingResume ? "Uploading..." : "Upload First Resume"}
              <input
                type="file"
                accept=".pdf,.docx,.doc"
                onChange={handleFileUpload}
                disabled={uploadingResume}
                className="hidden"
              />
            </label>
          </div>
        ) : (
          <div className="space-y-4">
            {candidates.map((candidate) => (
              <div
                key={candidate.id}
                className="bg-white rounded-xl shadow-sm p-6 flex items-center justify-between"
              >
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <h3 className="font-semibold text-gray-900">
                      {candidate.name || "Unknown Candidate"}
                    </h3>
                    <span className="px-2 py-1 bg-green-100 text-green-700 text-xs rounded">
                      Parsed
                    </span>
                  </div>
                  <div className="flex items-center gap-4 text-sm text-gray-500">
                    {candidate.email && <span>{candidate.email}</span>}
                    {candidate.years_experience && (
                      <span>{candidate.years_experience} years experience</span>
                    )}
                  </div>
                  {candidate.skills && candidate.skills.length > 0 && (
                    <div className="flex flex-wrap gap-1 mt-2">
                      {candidate.skills.slice(0, 8).map((skill, i) => (
                        <span
                          key={i}
                          className="px-2 py-0.5 bg-gray-100 text-gray-600 text-xs rounded"
                        >
                          {skill}
                        </span>
                      ))}
                      {candidate.skills.length > 8 && (
                        <span className="px-2 py-0.5 text-gray-400 text-xs">
                          +{candidate.skills.length - 8} more
                        </span>
                      )}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-3">
                  <button
                    onClick={() => router.push(`/jobs/${jobId}/candidates/${candidate.id}`)}
                    className="px-4 py-2 text-sm border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition"
                  >
                    View Details
                  </button>
                  <button
                    onClick={() => handleEvaluateCandidate(candidate.id)}
                    disabled={evaluatingId === candidate.id}
                    className="px-4 py-2 text-sm bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition disabled:opacity-50"
                  >
                    {evaluatingId === candidate.id ? "Evaluating..." : "Evaluate"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
