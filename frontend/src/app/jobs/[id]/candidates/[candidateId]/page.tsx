"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { api, waitForTaskCompletion, type Job, type Candidate } from "@/services/api";
import { useNotifications } from "@/components/notifications";
import { TaskProgressBanner } from "@/components/task-progress-banner";

export default function CandidateDetailPage() {
  const router = useRouter();
  const params = useParams();
  const jobId = Number(params.id);
  const candidateId = Number(params.candidateId);
  const { success, error: notifyError } = useNotifications();

  const [job, setJob] = useState<Job | null>(null);
  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [evaluating, setEvaluating] = useState(false);
  const [evaluationStatus, setEvaluationStatus] = useState<string | null>(null);

  useEffect(() => {
    loadJob();
    loadCandidate();
  }, [jobId, candidateId]);

  const loadJob = async () => {
    try {
      const data = await api.getJob(jobId);
      setJob(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load job");
    }
  };

  const loadCandidate = async () => {
    try {
      const data = await api.getCandidate(candidateId);
      setCandidate(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load candidate");
    } finally {
      setLoading(false);
    }
  };

  const handleEvaluate = async () => {
    setEvaluating(true);
    setEvaluationStatus("Queueing evaluation task...");
    try {
      const task = await api.evaluateCandidate(candidateId);
      success(`Evaluation queued as task #${task.task_id}`, "Evaluation queued");
      setEvaluationStatus(`Task #${task.task_id} queued. Checking status in the background...`);
      void (async () => {
        const finalTask = await waitForTaskCompletion(task.task_id, { timeoutMs: 60000 });
        if (finalTask.timed_out) {
          notifyError(`Task #${task.task_id} is still processing. Refresh later to check progress.`, "Evaluation still processing");
          setEvaluationStatus(`Task #${task.task_id} is still processing. Refresh later to check progress.`);
          return;
        }
        if (finalTask.status === "completed") {
          success(`Task #${task.task_id} completed successfully.`, "Evaluation complete");
          setEvaluationStatus(`Task #${task.task_id} completed.`);
          await loadCandidate();
          return;
        }
        notifyError(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`, "Evaluation failed");
        setEvaluationStatus(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`);
        await loadCandidate();
      })();
    } catch (err) {
      notifyError(err instanceof Error ? err.message : "Failed to evaluate candidate", "Evaluation failed");
      setEvaluationStatus(null);
    } finally {
      setEvaluating(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm("Are you sure you want to delete this candidate?")) return;
    
    try {
      await api.deleteCandidate(candidateId);
      success("Candidate deleted successfully.", "Delete complete");
      router.push(`/jobs/${jobId}/candidates`);
    } catch (err) {
      notifyError(err instanceof Error ? err.message : "Failed to delete candidate", "Delete failed");
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading candidate...</p>
        </div>
      </div>
    );
  }

  if (error || !candidate) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-600">{error || "Candidate not found"}</p>
          <button
            onClick={() => router.push(`/jobs/${jobId}/candidates`)}
            className="mt-4 text-blue-600 hover:underline"
          >
            Go back to candidates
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
                onClick={() => router.push(`/jobs/${jobId}/candidates`)}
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
                <h1 className="text-2xl font-bold text-gray-900">
                  {candidate.name || "Unknown Candidate"}
                </h1>
                <p className="text-sm text-gray-500">{job?.title}</p>
              </div>
            </div>
            <div className="flex gap-3">
              <button
                onClick={() => router.push(`/jobs/${jobId}/rankings`)}
                className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition"
              >
                View Rankings
              </button>
              <button
                onClick={handleEvaluate}
                disabled={evaluating}
                className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition disabled:opacity-50"
              >
                {evaluating ? "Evaluating..." : "Evaluate"}
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 py-8">
        <TaskProgressBanner message={evaluationStatus} />
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-6">
            {/* Basic Info */}
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Candidate Information</h2>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-sm text-gray-500">Name</p>
                  <p className="text-gray-900">{candidate.name || "Not available"}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Email</p>
                  <p className="text-gray-900">{candidate.email || "Not available"}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Years of Experience</p>
                  <p className="text-gray-900">{candidate.years_experience || "Not available"}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Parsed Status</p>
                  <p className="text-gray-900">
                    {candidate.skills && candidate.skills.length > 0 ? "Successfully parsed" : "Pending"}
                  </p>
                </div>
              </div>
            </div>

            {/* Skills */}
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Extracted Skills</h2>
              {candidate.skills && candidate.skills.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {candidate.skills.map((skill, i) => (
                    <span
                      key={i}
                      className="px-3 py-1 bg-blue-100 text-blue-700 text-sm rounded-full"
                    >
                      {skill}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-gray-500">No skills extracted yet. Upload a resume to parse skills.</p>
              )}
            </div>

            {/* Actions */}
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Actions</h2>
              <div className="flex gap-3">
                <button
                  onClick={handleEvaluate}
                  disabled={evaluating}
                  className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition disabled:opacity-50"
                >
                  {evaluating ? "Evaluating..." : "Evaluate Candidate"}
                </button>
                <button
                  onClick={handleDelete}
                  className="px-4 py-2 border border-red-300 text-red-600 rounded-lg hover:bg-red-50 transition"
                >
                  Delete Candidate
                </button>
              </div>
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Job Details */}
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Job Details</h2>
              <div className="space-y-4">
                <div>
                  <p className="text-sm font-medium text-gray-700">Required Skills</p>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {job?.required_skills?.map((skill, i) => (
                      <span
                        key={i}
                        className="px-2 py-0.5 bg-blue-100 text-blue-700 text-xs rounded"
                      >
                        {skill}
                      </span>
                    )) || <span className="text-gray-400 text-sm">Not analyzed</span>}
                  </div>
                </div>
                <div>
                  <p className="text-sm font-medium text-gray-700">Role</p>
                  <p className="text-gray-600">{job?.role || "Not analyzed"}</p>
                </div>
                <div>
                  <p className="text-sm font-medium text-gray-700">Experience Level</p>
                  <p className="text-gray-600">{job?.experience_level || "Not analyzed"}</p>
                </div>
              </div>
            </div>

            {/* Status */}
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Status</h2>
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Resume Parsed</span>
                  <span className={`px-2 py-1 text-xs rounded ${
                    candidate.skills && candidate.skills.length > 0
                      ? "bg-green-100 text-green-700"
                      : "bg-yellow-100 text-yellow-700"
                  }`}>
                    {candidate.skills && candidate.skills.length > 0 ? "Done" : "Pending"}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Evaluation</span>
                  <span className="px-2 py-1 bg-gray-100 text-gray-700 text-xs rounded">
                    Not Started
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Ranking</span>
                  <span className="px-2 py-1 bg-gray-100 text-gray-700 text-xs rounded">
                    Pending
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
