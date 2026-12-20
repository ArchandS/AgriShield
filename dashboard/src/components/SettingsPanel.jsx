import React from "react";

export default function SettingsPanel({ data, demoMode, onToggleDemo }) {
  const stats = data?.feedback_stats || {};
  return (
    <div className="space-y-5">
      <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-[#143322]">
            Demonstration Mode (For Hackathon Judges)
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Switch to curated offline DEMO DATA comparing an Ooty cold-pocket tomato plot vs an upper ridge plot. Keeps demo data separate from live DynamoDB data.
          </p>
        </div>
        <button
          onClick={onToggleDemo}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition ${
            demoMode
              ? "bg-amber-500 text-slate-950 hover:bg-amber-400"
              : "bg-[#143322] text-white hover:bg-[#1E4A32]"
          }`}
        >
          {demoMode ? "Exit Demo Mode (Return to Live)" : "Enable Demo Mode"}
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm space-y-2 text-xs">
          <h3 className="text-sm font-bold text-[#143322]">System &amp; AWS Configuration</h3>
          <div className="flex justify-between py-1.5 border-b border-slate-100">
            <span className="text-slate-500">Backend Mode</span>
            <span className="font-bold text-[#143322] uppercase">{data?.mode || "local"}</span>
          </div>
          <div className="flex justify-between py-1.5 border-b border-slate-100">
            <span className="text-slate-500">Cost-Safe Dry Run</span>
            <span className="font-bold">{data?.dry_run ? "ENABLED (No paid AI/SMS)" : "DISABLED"}</span>
          </div>
          <div className="flex justify-between py-1.5 border-b border-slate-100">
            <span className="text-slate-500">Agronomy Rules Verified</span>
            <span className="font-bold text-rose-700">
              {data?.banners?.unverified_agronomy ? "NO (Placeholders)" : "YES"}
            </span>
          </div>
          <div className="flex justify-between py-1.5">
            <span className="text-slate-500">API Endpoint</span>
            <span className="font-mono text-[11px] truncate max-w-[200px]">
              {import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"}
            </span>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm space-y-2 text-xs">
          <h3 className="text-sm font-bold text-[#143322]">Officer / Admin Analytics Summary</h3>
          <div className="flex justify-between py-1.5 border-b border-slate-100">
            <span className="text-slate-500">Total Registered Plots</span>
            <span className="font-bold">{data?.plots?.length || 0}</span>
          </div>
          <div className="flex justify-between py-1.5 border-b border-slate-100">
            <span className="text-slate-500">Total Alerts Stored</span>
            <span className="font-bold">{stats.total_alerts ?? data?.alerts?.length ?? 0}</span>
          </div>
          <div className="flex justify-between py-1.5 border-b border-slate-100">
            <span className="text-slate-500">Confirmed Hazard Reports</span>
            <span className="font-bold text-red-700">{stats.hazard_confirmed ?? 0}</span>
          </div>
          <div className="flex justify-between py-1.5">
            <span className="text-slate-500">Feedback Submission Rate</span>
            <span className="font-bold text-emerald-700">{stats.submission_rate_pct ?? 0}%</span>
          </div>
        </div>
      </div>
    </div>
  );
}
