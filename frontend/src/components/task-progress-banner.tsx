"use client";

import clsx from "clsx";

type TaskPhase = "queued" | "processing" | "completed" | "failed" | "info";

function inferPhase(message: string): TaskPhase {
  const normalized = message.toLowerCase();

  if (normalized.includes("failed") || normalized.includes("error")) {
    return "failed";
  }
  if (normalized.includes("completed") || normalized.includes("done")) {
    return "completed";
  }
  if (normalized.includes("processing") || normalized.includes("running")) {
    return "processing";
  }
  if (normalized.includes("queued") || normalized.includes("queueing") || normalized.includes("waiting")) {
    return "queued";
  }
  return "info";
}

const phaseStyles: Record<TaskPhase, { label: string; wrapper: string; pill: string }> = {
  queued: {
    label: "Queued",
    wrapper: "border-amber-200 bg-amber-50 text-amber-900",
    pill: "bg-amber-100 text-amber-700",
  },
  processing: {
    label: "Processing",
    wrapper: "border-blue-200 bg-blue-50 text-blue-900",
    pill: "bg-blue-100 text-blue-700",
  },
  completed: {
    label: "Completed",
    wrapper: "border-emerald-200 bg-emerald-50 text-emerald-900",
    pill: "bg-emerald-100 text-emerald-700",
  },
  failed: {
    label: "Failed",
    wrapper: "border-red-200 bg-red-50 text-red-900",
    pill: "bg-red-100 text-red-700",
  },
  info: {
    label: "Update",
    wrapper: "border-slate-200 bg-slate-50 text-slate-900",
    pill: "bg-slate-100 text-slate-700",
  },
};

export function TaskProgressBanner({ message, className }: { message: string | null; className?: string }) {
  if (!message) {
    return null;
  }

  const phase = inferPhase(message);
  const styles = phaseStyles[phase];

  return (
    <div className={clsx("mb-4 rounded-xl border px-4 py-3 shadow-sm", styles.wrapper, className)}>
      <div className="flex items-start gap-3">
        <span className={clsx("mt-0.5 rounded-full px-2.5 py-1 text-xs font-semibold uppercase tracking-wide", styles.pill)}>
          {styles.label}
        </span>
        <p className="text-sm leading-6">{message}</p>
      </div>
    </div>
  );
}
