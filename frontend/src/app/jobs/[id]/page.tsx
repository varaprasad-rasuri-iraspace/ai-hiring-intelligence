"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { api, waitForTaskCompletion, type Job, type Candidate } from "@/services/api";
import { useNotifications } from "@/components/notifications";
import { TaskProgressBanner } from "@/components/task-progress-banner";

export default function JobDetailPage() {
  const router = useRouter();
  const params = useParams();
  const jobId = Number(params.id);
  const { success, error: notifyError } = useNotifications();

  const [job, setJob] = useState<Job | null>(null);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploadingResume, setUploadingResume] = useState(false);
  const [uploadStatusMessage, setUploadStatusMessage] = useState<string | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleting, setDeleting] = useState(false);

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
    } finally {
      setLoading(false);
    }
  };

  const loadCandidates = async () => {
    try {
      const data = await api.listCandidatesByJob(jobId);
      setCandidates(data || []);
    } catch (err) {
      console.error("Failed to load candidates:", err);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadingResume(true);
    setUploadStatusMessage("Queueing resume parsing task...");
    try {
      const task = await api.uploadResume(jobId, file);
      success(`Resume queued as task #${task.task_id}`, "Upload queued");
      setUploadStatusMessage(`Task #${task.task_id} queued. Checking status in the background...`);
      void (async () => {
        const finalTask = await waitForTaskCompletion(task.task_id, { timeoutMs: 60000 });
        if (finalTask.timed_out) {
          notifyError(`Task #${task.task_id} is still processing. Refresh later to check progress.`, "Resume still processing");
          setUploadStatusMessage(`Task #${task.task_id} is still processing. Refresh later to check progress.`);
          return;
        }
        if (finalTask.status === "completed") {
          success(`Task #${task.task_id} completed successfully.`, "Resume parsed");
          setUploadStatusMessage(`Task #${task.task_id} completed.`);
          await loadCandidates();
          return;
        }
        notifyError(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`, "Resume parsing failed");
        setUploadStatusMessage(`Task #${task.task_id} failed: ${finalTask.error || "Unknown error"}`);
        await loadCandidates();
      })();
    } catch (err) {
      notifyError(err instanceof Error ? err.message : "Failed to upload resume", "Upload failed");
      setUploadStatusMessage(null);
    } finally {
      setUploadingResume(false);
    }
  };

  const handleDeleteJob = async () => {
    setDeleting(true);
    try {
      await api.deleteJob(jobId);
      success("Job deleted successfully.", "Delete complete");
      router.push("/");
    } catch (err) {
      notifyError(err instanceof Error ? err.message : "Failed to delete job", "Delete failed");
      setDeleting(false);
      setShowDeleteConfirm(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading job...</p>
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
                onClick={() => router.push("/")}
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
                <h1 className="text-2xl font-bold text-gray-900">{job.title}</h1>
                <p className="text-sm text-gray-500">
                  Created {new Date(job.created_at).toLocaleDateString()}
                </p>
              </div>
            </div>
            <div className="flex gap-3">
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
        <TaskProgressBanner message={uploadStatusMessage} />
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-6">
            {/* Job Description */}
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                Job Description
              </h2>
              <div className="prose prose-sm max-w-none text-gray-600 whitespace-pre-wrap">
                {job.description}
              </div>
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* JD Analysis */}
            {job.is_analyzed && job.role && (
              <div className="bg-white rounded-xl shadow-sm p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">
                  AI Analysis
                </h2>
                <div className="space-y-4">
                  <div>
                    <p className="text-sm font-medium text-gray-700">Role</p>
                    <p className="text-sm text-gray-600">{job.role}</p>
                  </div>
                  {job.experience_level && (
                    <div>
                      <p className="text-sm font-medium text-gray-700">Experience</p>
                      <p className="text-sm text-gray-600">{job.experience_level}</p>
                    </div>
                  )}
                  {job.required_skills && job.required_skills.length > 0 && (
                    <div>
                      <p className="text-sm font-medium text-gray-700 mb-2">
                        Required Skills
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {job.required_skills.map((skill: string, i: number) => (
                          <span
                            key={i}
                            className="px-2 py-1 bg-blue-100 text-blue-700 text-xs rounded"
                          >
                            {skill}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                  {job.optional_skills && job.optional_skills.length > 0 && (
                    <div>
                      <p className="text-sm font-medium text-gray-700 mb-2">
                        Optional Skills
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {job.optional_skills.map((skill: string, i: number) => (
                          <span
                            key={i}
                            className="px-2 py-1 bg-gray-100 text-gray-700 text-xs rounded"
                          >
                            {skill}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Candidates Summary */}
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                Candidates
              </h2>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Total Candidates</span>
                  <span className="text-lg font-semibold text-gray-900">{candidates.length}</span>
                </div>
                <button
                  onClick={() => router.push(`/jobs/${jobId}/candidates`)}
                  className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50 rounded-lg transition flex items-center justify-between"
                >
                  <span>View Candidates</span>
                  <span className="text-blue-600">→</span>
                </button>
                <button
                  onClick={() => router.push(`/jobs/${jobId}/rankings`)}
                  className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50 rounded-lg transition flex items-center justify-between"
                >
                  <span>View Rankings</span>
                  <span className="text-blue-600">→</span>
                </button>
              </div>
            </div>

            {/* Delete Job */}
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                Danger Zone
              </h2>
              {!showDeleteConfirm ? (
                <button
                  onClick={() => setShowDeleteConfirm(true)}
                  className="w-full px-4 py-2 text-left text-sm text-red-600 hover:bg-red-50 rounded-lg transition"
                >
                  Delete Job
                </button>
              ) : (
                <div className="space-y-3">
                  <p className="text-sm text-gray-600">Are you sure? This action cannot be undone.</p>
                  <div className="flex gap-2">
                    <button
                      onClick={() => setShowDeleteConfirm(false)}
                      className="flex-1 px-3 py-2 text-sm border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={handleDeleteJob}
                      disabled={deleting}
                      className="flex-1 px-3 py-2 text-sm bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:opacity-50"
                    >
                      {deleting ? "Deleting..." : "Delete"}
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
