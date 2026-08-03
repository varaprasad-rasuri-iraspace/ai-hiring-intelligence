// Dashboard page for AI Hiring Intelligence System

"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { api, type Job, type Candidate } from "@/services/api";

// Error boundary component for runtime error handling
function ErrorFallback({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center">
      <div className="bg-white rounded-xl shadow-sm p-8 max-w-md text-center">
        <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <svg className="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">Something went wrong</h3>
        <p className="text-gray-500 mb-4">{error.message}</p>
        <button
          onClick={reset}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
        >
          Try Again
        </button>
      </div>
    </div>
  );
}

function QueueHealthBadge() {
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string>("Checking queue health...");
  const [healthy, setHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    let mounted = true;

    const load = async () => {
      try {
        const health = await api.getQueueHealth();
        if (!mounted) return;
        setHealthy(health.available);
        setMessage(
          health.available
            ? `Queue healthy. Resume: ${health.resume_queue_length ?? 0}, Eval: ${health.evaluate_queue_length ?? 0}, Rank: ${health.ranking_queue_length ?? 0}`
            : health.message
        );
      } catch (err) {
        if (!mounted) return;
        setHealthy(false);
        setMessage(err instanceof Error ? err.message : "Queue health check failed");
      } finally {
        if (mounted) setLoading(false);
      }
    };

    void load();
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <div className={`rounded-xl border px-4 py-3 text-sm ${healthy ? "border-green-200 bg-green-50 text-green-700" : healthy === false ? "border-red-200 bg-red-50 text-red-700" : "border-gray-200 bg-white text-gray-600"}`}>
      <div className="font-semibold mb-1">Queue Health</div>
      <div>{loading ? "Checking..." : message}</div>
    </div>
  );
}

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<"jobs" | "candidates">("jobs");
  const [pageError, setPageError] = useState<Error | null>(null);

  // Global error handler for this component
  useEffect(() => {
    const handleError = (error: ErrorEvent) => {
      console.error("Runtime error caught:", error);
      setPageError(error.error || new Error("An unexpected error occurred"));
    };
    window.addEventListener("error", handleError);
    return () => window.removeEventListener("error", handleError);
  }, []);

  if (pageError) {
    return <ErrorFallback error={pageError} reset={() => setPageError(null)} />;
  }

  return (
    <main className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">
                AI Hiring Intelligence
              </h1>
              <p className="text-sm text-gray-500">
                Intelligent Candidate Evaluation System
              </p>
            </div>
            <div className="flex gap-3">
              <Link
                href="/jobs/new"
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
              >
                + New Job
              </Link>
            </div>
          </div>
          <div className="mt-4 max-w-md">
            <QueueHealthBadge />
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Tabs */}
        <div className="flex gap-4 mb-6 border-b">
          <button
            onClick={() => setActiveTab("jobs")}
            className={`pb-3 px-2 font-medium transition ${
              activeTab === "jobs"
                ? "border-b-2 border-blue-600 text-blue-600"
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            Jobs
          </button>
          <button
            onClick={() => setActiveTab("candidates")}
            className={`pb-3 px-2 font-medium transition ${
              activeTab === "candidates"
                ? "border-b-2 border-blue-600 text-blue-600"
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            All Candidates
          </button>
        </div>

        {/* Content based on tab */}
        {activeTab === "jobs" ? (
          <JobsSection />
        ) : (
          <CandidatesSection />
        )}
      </div>
    </main>
  );
}

function JobsSection() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadJobs();
  }, []);

  const loadJobs = async () => {
    try {
      const data = await api.listJobs();
      // Validate data is array to prevent runtime errors
      if (Array.isArray(data)) {
        setJobs(data);
      } else {
        console.warn("Invalid jobs data format:", data);
        setJobs([]);
      }
      setError(null);
    } catch (error) {
      console.error("Failed to load jobs:", error);
      setError(error instanceof Error ? error.message : "Failed to load jobs");
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm p-8 text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
        <p className="mt-4 text-gray-600">Loading jobs...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-xl shadow-sm p-8 text-center">
        <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <svg
            className="w-8 h-8 text-red-600"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">
          Failed to Load Jobs
        </h3>
        <p className="text-gray-500 mb-6">{error}</p>
        <button
          onClick={loadJobs}
          className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
        >
          Try Again
        </button>
      </div>
    );
  }

  if (jobs.length === 0) {
    return (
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
              d="M21 13.255A23.931 23.931 0 0112 15c-3.497 0-6.783-.812-9.75-2.145"
            />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">No Jobs Yet</h3>
        <p className="text-gray-500 mb-6">
          Create a job posting to start evaluating candidates
        </p>
        <Link
          href="/jobs/new"
          className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
        >
          Create First Job
        </Link>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {jobs.map((job) => (
        <Link
          key={job.id}
          href={`/jobs/${job.id}`}
          className="bg-white rounded-xl shadow-sm p-6 hover:shadow-md transition"
        >
          <h3 className="font-semibold text-gray-900 mb-2">{job.title}</h3>
          <p className="text-sm text-gray-500 line-clamp-2 mb-4">
            {job.description}
          </p>
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>{new Date(job.created_at).toLocaleDateString()}</span>
            <span className="text-blue-600">View →</span>
          </div>
        </Link>
      ))}
    </div>
  );
}

function CandidatesSection() {
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadCandidates();
  }, []);

  const loadCandidates = async () => {
    try {
      const data = await api.listAllCandidates();
      // Validate data is array to prevent runtime errors
      if (Array.isArray(data)) {
        setCandidates(data);
      } else {
        console.warn("Invalid candidates data format:", data);
        setCandidates([]);
      }
      setError(null);
    } catch (error) {
      console.error("Failed to load candidates:", error);
      setError(error instanceof Error ? error.message : "Failed to load candidates");
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm p-8 text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
        <p className="mt-4 text-gray-600">Loading candidates...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-xl shadow-sm p-8 text-center">
        <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <svg className="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">Failed to Load Candidates</h3>
        <p className="text-gray-500 mb-6">{error}</p>
        <button
          onClick={loadCandidates}
          className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
        >
          Try Again
        </button>
      </div>
    );
  }

  if (candidates.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow-sm p-8 text-center">
        <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">No Candidates</h3>
        <p className="text-gray-500 mb-6">Upload resumes to a job to see candidates here</p>
        <Link href="/" className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition">
          Go to Jobs
        </Link>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {candidates.map((candidate) => (
        <Link
          key={candidate.id}
          href={`/jobs/${candidate.job_id}/candidates/${candidate.id}`}
          className="bg-white rounded-xl shadow-sm p-6 hover:shadow-md transition"
        >
          <h3 className="font-semibold text-gray-900 mb-2">{candidate.name || "Unnamed Candidate"}</h3>
          <p className="text-sm text-gray-500 mb-2">{candidate.email || "No email"}</p>
          {candidate.skills && candidate.skills.length > 0 && (
            <div className="flex flex-wrap gap-1 mb-4">
              {candidate.skills.slice(0, 3).map((skill: string, idx: number) => (
                <span key={idx} className="px-2 py-1 bg-blue-50 text-blue-600 text-xs rounded">
                  {skill}
                </span>
              ))}
              {candidate.skills.length > 3 && (
                <span className="px-2 py-1 bg-gray-100 text-gray-500 text-xs rounded">
                  +{candidate.skills.length - 3} more
                </span>
              )}
            </div>
          )}
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>{candidate.years_experience ? `${candidate.years_experience} years exp` : "Experience unknown"}</span>
            <span className="text-blue-600">View →</span>
          </div>
        </Link>
      ))}
    </div>
  );
}
