import React, { useEffect, useState } from "react";
import { fetchDashboard, triggerNightlyLocal } from "./api/client";
import Banners from "./components/Banners";
import RiskMap from "./components/RiskMap";
import AlertsTable from "./components/AlertsTable";
import ReportsPanel from "./components/ReportsPanel";
import PhoneSimulator from "./components/PhoneSimulator";
import RegisterPlotPanel from "./components/RegisterPlotPanel";

export default function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("overview");
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [running, setRunning] = useState(false);

  async function load() {
    try {
      setError("");
      const d = await fetchDashboard();
      setData(d);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleRunNightly() {
    setRunning(true);
    try {
      await triggerNightlyLocal();
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-slate-900 text-white px-4 py-3 shadow">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold tracking-tight">AgriShield Officer Dashboard</h1>
            <p className="text-xs text-slate-300">
              Plot-level frost &amp; rain risk advisory — Nilgiris &amp; Western Ghats
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {["overview", "alerts", "reports", "register", "phone"].map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize ${
                  tab === t
                    ? "bg-emerald-500 text-slate-950"
                    : "bg-slate-800 text-slate-200 hover:bg-slate-700"
                }`}
              >
                {t === "phone" ? "Phone Simulator" : t === "register" ? "Register Plot" : t}
              </button>
            ))}
            <button
              onClick={handleRunNightly}
              disabled={running}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-amber-400 text-slate-950 hover:bg-amber-300 disabled:opacity-50"
            >
              {running ? "Running..." : "Run Nightly"}
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto p-4">
        <Banners banners={data?.banners} mode={data?.mode || "local"} />

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-red-100 text-red-900 text-sm border border-red-300">
            API Error: {error}. Make sure `python -m src.cli serve` is running.
          </div>
        )}

        {!data && !error && (
          <div className="p-8 text-center text-slate-500 text-sm">Loading dashboard...</div>
        )}

        {data && tab === "overview" && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <div className="bg-white rounded-xl border border-slate-200 p-3 shadow-sm">
                <div className="text-xs text-slate-500">Registered Plots</div>
                <div className="text-2xl font-bold">{data.plots?.length || 0}</div>
              </div>
              <div className="bg-white rounded-xl border border-slate-200 p-3 shadow-sm">
                <div className="text-xs text-slate-500">High Frost Plots</div>
                <div className="text-2xl font-bold text-red-600">
                  {(data.plots || []).filter((p) => p.latest_alert?.frost_tier === "High").length}
                </div>
              </div>
              <div className="bg-white rounded-xl border border-slate-200 p-3 shadow-sm">
                <div className="text-xs text-slate-500">Heavy / Extreme Rain</div>
                <div className="text-2xl font-bold text-amber-600">
                  {(data.plots || []).filter((p) => ["heavy", "extreme"].includes(p.latest_alert?.rain_tier)).length}
                </div>
              </div>
              <div className="bg-white rounded-xl border border-slate-200 p-3 shadow-sm">
                <div className="text-xs text-slate-500">Farmer Reports</div>
                <div className="text-2xl font-bold text-emerald-700">{data.reports?.length || 0}</div>
              </div>
            </div>
            <RiskMap plots={data.plots} />
            <AlertsTable
              alerts={data.alerts}
              onSelectAlert={(a) => {
                setSelectedAlert(a);
                setTab("phone");
              }}
            />
          </div>
        )}

        {data && tab === "alerts" && (
          <AlertsTable
            alerts={data.alerts}
            onSelectAlert={(a) => {
              setSelectedAlert(a);
              setTab("phone");
            }}
          />
        )}

        {data && tab === "reports" && (
          <ReportsPanel
            plots={data.plots}
            reports={data.reports}
            calibrations={data.calibrations}
            onSubmitted={load}
          />
        )}

        {data && tab === "register" && (
          <RegisterPlotPanel onRegistered={load} />
        )}

        {data && tab === "phone" && (
          <PhoneSimulator
            alerts={data.alerts}
            selectedAlert={selectedAlert}
            onSelectAlert={setSelectedAlert}
          />
        )}
      </main>
    </div>
  );
}
