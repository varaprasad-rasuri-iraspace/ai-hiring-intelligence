"use client";

import { useNotifications } from "@/components/notifications";

export default function NotificationSmokePage() {
  const { success } = useNotifications();

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-12 text-slate-50">
      <div className="mx-auto flex max-w-2xl flex-col gap-8 rounded-3xl border border-white/10 bg-white/5 p-8 shadow-2xl shadow-cyan-950/40 backdrop-blur">
        <div className="space-y-3">
          <p className="text-sm uppercase tracking-[0.35em] text-cyan-300">Smoke Test</p>
          <h1 className="text-4xl font-semibold tracking-tight">Notification Smoke Test</h1>
          <p className="max-w-xl text-sm leading-6 text-slate-300">
            This hidden route exists only to verify that the toast system is wired correctly in
            CI and in the live app.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => success("Notification delivered successfully.", "Smoke test passed")}
            className="rounded-full bg-cyan-400 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300"
          >
            Trigger notification
          </button>
        </div>
      </div>
    </main>
  );
}
