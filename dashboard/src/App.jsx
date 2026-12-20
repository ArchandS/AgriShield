import React, { useEffect, useState } from "react";
import { fetchDashboard, triggerNightlyLocal } from "./api/client";
import Banners from "./components/Banners";
import RiskMap from "./components/RiskMap";
import AlertsTable from "./components/AlertsTable";
import ReportsPanel from "./components/ReportsPanel";
import PhoneSimulator from "./components/PhoneSimulator";
import MyPlotsPanel from "./components/MyPlotsPanel";
import PlotComparison from "./components/PlotComparison";
import FrostAnalysis from "./components/FrostAnalysis";
import WeatherMonitor from "./components/WeatherMonitor";
import WhatIfSimulator from "./components/WhatIfSimulator";
import SettingsPanel from "./components/SettingsPanel";
import { DEMO_SAMPLE_PLOTS, getPlotFrostCategory } from "./utils/frostModel";

const NAV_ITEMS = [
  { id: "overview", label: "Overview" },
  { id: "plots", label: "My Farm Plots" },
  { id: "compare", label: "Plot Comparison" },
  { id: "analysis", label: "Frost Risk Analysis" },
  { id: "forecast", label: "Weather Forecast" },
  { id: "alerts", label: "Alert Center" },
  { id: "simulator", label: "What-If Simulator" },
  { id: "feedback", label: "Farmer Feedback" },
  { id: "phone", label: "Tamil Voice & Phone" },
  { id: "settings", label: "Settings & Demo" },
];

export default function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("overview");
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [running, setRunning] = useState(false);
  const [demoMode, setDemoMode] = useState(false);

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
    if (data?.mode === "aws") {
      setError(
        "In AWS mode, nightly runs are scheduled at 16:00 IST via EventBridge + Step Functions. Click Refresh to load the latest DynamoDB alerts."
      );
      return;
    }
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

  const activePlots = demoMode ? DEMO_SAMPLE_PLOTS : data?.plots || [];
  const activeAlerts = demoMode
    ? DEMO_SAMPLE_PLOTS.map((p) => p.latest_alert)
    : data?.alerts || [];

  const counts = { LOW: 0, MODERATE: 0, HIGH: 0, CRITICAL: 0 };
  activePlots.forEach((p) => {
    const c = getPlotFrostCategory(p);
    counts[c] = (counts[c] || 0) + 1;
  });

  const activeNav = NAV_ITEMS.find((n) => n.id === tab) || NAV_ITEMS[0];

  return (
    <div className="min-h-screen bg-[#F6F8F5] text-slate-900 flex flex-col md:flex-row">
      {/* Forest Green SaaS Sidebar */}
      <aside className="w-full md:w-64 bg-[#143322] text-white flex-shrink-0 flex flex-col justify-between">
        <div>
          <div className="px-5 py-5 border-b border-white/10 flex items-center justify-between md:block">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-lime-400 text-[#143322] font-black flex items-center justify-center text-sm shadow-sm">
                AS
              </div>
              <div>
                <div className="font-bold tracking-tight text-base">AgriShield</div>
                <div className="text-[11px] text-emerald-200/80">Plot Frost Intelligence</div>
              </div>
            </div>
          </div>

          <nav className="p-3 flex md:flex-col gap-1 overflow-x-auto">
            {NAV_ITEMS.map((item) => {
              const active = tab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setTab(item.id)}
                  className={`text-left px-3.5 py-2 rounded-xl text-xs font-semibold transition flex-shrink-0 md:w-full ${
                    active
                      ? "bg-lime-400 text-[#143322] shadow-sm"
                      : "text-emerald-100/85 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="hidden md:block p-4 border-t border-white/10 text-xs text-emerald-100/80 space-y-2">
          <div className="flex items-center justify-between">
            <span>Mode: <b className="text-white uppercase">{demoMode ? "DEMO" : data?.mode || "local"}</b></span>
            <span className="w-2 h-2 rounded-full bg-lime-400" />
          </div>
          <button
            onClick={() => setDemoMode(!demoMode)}
            className="w-full py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white text-[11px] font-semibold"
          >
            {demoMode ? "Exit Demo Mode" : "Switch to Demo Mode"}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white/90 backdrop-blur border-b border-[#E4EAE2] px-6 py-3.5 flex flex-wrap items-center justify-between gap-3 sticky top-0 z-10">
          <div className="flex items-center gap-3">
            <h1 className="text-lg font-bold text-[#143322]">{activeNav.label}</h1>
            {demoMode && (
              <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-100 text-amber-900 border border-amber-300">
                DEMO DATA
              </span>
            )}
          </div>
          <div className="flex items-center gap-2.5">
            <button
              onClick={load}
              className="px-3.5 py-1.5 rounded-xl border border-[#DCE3DA] text-xs font-semibold text-[#143322] hover:bg-[#F6F8F5]"
            >
              Refresh
            </button>
            <button
              onClick={handleRunNightly}
              disabled={running}
              className="px-4 py-1.5 rounded-xl text-xs font-semibold bg-[#143322] text-white hover:bg-[#1E4A32] disabled:opacity-50"
            >
              {running ? "Running..." : "Run Nightly"}
            </button>
          </div>
        </header>

        <main className="p-4 md:p-6 max-w-7xl w-full mx-auto space-y-5">
          <Banners banners={data?.banners} mode={demoMode ? "DEMO" : data?.mode || "local"} />

          {error && (
            <div className="p-3.5 rounded-2xl bg-amber-50 text-amber-950 text-xs border border-amber-300">
              {error}
            </div>
          )}

          {!data && !demoMode && !error && (
            <div className="p-12 text-center text-slate-500 text-sm">Loading AgriShield...</div>
          )}

          {(data || demoMode) && tab === "overview" && (
            <div className="space-y-5">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
                <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
                  <div className="text-xs text-slate-500">Registered Plots</div>
                  <div className="text-2xl font-black text-[#143322] mt-1">{activePlots.length}</div>
                </div>
                <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
                  <div className="text-xs text-slate-500">High / Critical Frost</div>
                  <div className="text-2xl font-black text-red-600 mt-1">
                    {counts.HIGH + counts.CRITICAL}
                  </div>
                </div>
                <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
                  <div className="text-xs text-slate-500">Confirmed Hazards</div>
                  <div className="text-2xl font-black text-amber-600 mt-1">
                    {data?.feedback_stats?.hazard_confirmed ?? 0}
                  </div>
                </div>
                <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
                  <div className="text-xs text-slate-500">Feedback Rate</div>
                  <div className="text-2xl font-black text-emerald-700 mt-1">
                    {data?.feedback_stats?.submission_rate_pct ?? 0}%
                  </div>
                </div>
              </div>

              {/* Risk Distribution Bar */}
              <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm flex flex-wrap items-center justify-between gap-4">
                <div className="text-xs font-bold text-[#143322] uppercase">
                  Plot Frost Risk Distribution
                </div>
                <div className="flex flex-wrap gap-3 text-xs font-semibold">
                  <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-900">LOW: {counts.LOW}</span>
                  <span className="px-3 py-1 rounded-full bg-amber-100 text-amber-900">MODERATE: {counts.MODERATE}</span>
                  <span className="px-3 py-1 rounded-full bg-red-100 text-red-900">HIGH: {counts.HIGH}</span>
                  <span className="px-3 py-1 rounded-full bg-rose-950 text-rose-100">CRITICAL: {counts.CRITICAL}</span>
                </div>
              </div>

              <RiskMap plots={activePlots} />

              <AlertsTable
                alerts={activeAlerts}
                demoMode={demoMode}
                onFeedbackSubmitted={load}
                onSelectAlert={(a) => {
                  setSelectedAlert(a);
                  setTab("phone");
                }}
              />
            </div>
          )}

          {(data || demoMode) && tab === "plots" && (
            <MyPlotsPanel
              plots={activePlots}
              onRegistered={load}
              onInspectPlot={() => setTab("analysis")}
              onComparePlot={() => setTab("compare")}
            />
          )}

          {(data || demoMode) && tab === "compare" && <PlotComparison plots={activePlots} />}

          {(data || demoMode) && tab === "analysis" && <FrostAnalysis plots={activePlots} />}

          {(data || demoMode) && tab === "forecast" && (
            <WeatherMonitor
              forecastStatus={data?.forecast_status}
              plots={activePlots}
              onRefresh={load}
            />
          )}

          {(data || demoMode) && tab === "alerts" && (
            <AlertsTable
              alerts={activeAlerts}
              demoMode={demoMode}
              onFeedbackSubmitted={load}
              onSelectAlert={(a) => {
                setSelectedAlert(a);
                setTab("phone");
              }}
            />
          )}

          {(data || demoMode) && tab === "simulator" && <WhatIfSimulator plots={activePlots} />}

          {(data || demoMode) && tab === "feedback" && (
            <ReportsPanel
              plots={activePlots}
              reports={data?.reports || []}
              calibrations={data?.calibrations || []}
              onSubmitted={load}
            />
          )}

          {(data || demoMode) && tab === "phone" && (
            <PhoneSimulator
              alerts={activeAlerts}
              selectedAlert={selectedAlert}
              onSelectAlert={setSelectedAlert}
              onReportSubmitted={load}
            />
          )}

          {(data || demoMode) && tab === "settings" && (
            <SettingsPanel
              data={data}
              demoMode={demoMode}
              onToggleDemo={() => setDemoMode(!demoMode)}
            />
          )}
        </main>
      </div>
    </div>
  );
}
