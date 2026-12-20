import React, { useEffect, useState } from "react";
import { fetchDashboard, triggerNightlyLocal } from "./api/client";
import Banners from "./components/Banners";
import RiskMap from "./components/RiskMap";
import AlertsTable from "./components/AlertsTable";
import ReportsPanel from "./components/ReportsPanel";
import PhoneSimulator from "./components/PhoneSimulator";
import RegisterPlotPanel from "./components/RegisterPlotPanel";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", desc: "Map & tonight's risk" },
  { id: "alerts", label: "Alerts", desc: "EN & Tamil advisories" },
  { id: "phone", label: "Phone & Voice", desc: "SMS & IVR call simulator" },
  { id: "reports", label: "Reports", desc: "Feedback & calibration" },
  { id: "register", label: "Register Plot", desc: "Add farmer plot" },
];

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

  const activeNav = NAV_ITEMS.find((n) => n.id === tab) || NAV_ITEMS[0];

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900 flex flex-col md:flex-row">
      {/* Left App Sidebar */}
      <aside className="w-full md:w-64 bg-slate-950 text-slate-100 flex-shrink-0 flex flex-col justify-between border-b md:border-b-0 md:border-r border-slate-800">
        <div>
          <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between md:block">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-emerald-500 text-slate-950 font-black flex items-center justify-center text-sm">
                AS
              </div>
              <div>
                <div className="font-bold tracking-tight text-base">AgriShield</div>
                <div className="text-[11px] text-slate-400">Hill-Plot Risk Advisory</div>
              </div>
            </div>
            <span className="md:hidden text-[11px] px-2 py-0.5 rounded-full bg-slate-800 text-emerald-300">
              {data?.mode || "local"}
            </span>
          </div>

          <nav className="p-3 flex md:flex-col gap-1 overflow-x-auto">
            {NAV_ITEMS.map((item) => {
              const active = tab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setTab(item.id)}
                  className={`text-left px-3.5 py-2.5 rounded-xl transition flex-shrink-0 md:w-full ${
                    active
                      ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                      : "text-slate-300 hover:bg-slate-900 hover:text-white border border-transparent"
                  }`}
                >
                  <div className="text-sm font-semibold">{item.label}</div>
                  <div className="text-[11px] text-slate-400 hidden md:block">
                    {item.desc}
                  </div>
                </button>
              );
            })}
          </nav>
        </div>

        <div className="hidden md:block p-4 border-t border-slate-800 text-xs text-slate-400 space-y-1">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            <span>Mode: <b className="text-slate-200">{data?.mode || "local"}</b></span>
          </div>
          <div>Region: Nilgiris &amp; Western Ghats</div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-6 py-3.5 flex flex-wrap items-center justify-between gap-3 sticky top-0 z-10">
          <div>
            <h1 className="text-lg font-bold text-slate-900">{activeNav.label}</h1>
            <p className="text-xs text-slate-500">{activeNav.desc}</p>
          </div>
          <div className="flex items-center gap-2.5">
            <button
              onClick={load}
              className="px-3 py-1.5 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Refresh
            </button>
            <button
              onClick={handleRunNightly}
              disabled={running}
              className="px-4 py-1.5 rounded-xl text-xs font-semibold bg-emerald-600 text-white hover:bg-emerald-700 disabled:opacity-50 shadow-sm"
            >
              {running ? "Running Pipeline..." : "Run Nightly"}
            </button>
          </div>
        </header>

        <main className="p-4 md:p-6 max-w-7xl w-full mx-auto space-y-4">
          <Banners banners={data?.banners} mode={data?.mode || "local"} />

          {error && (
            <div className="p-3.5 rounded-xl bg-red-50 text-red-900 text-sm border border-red-200">
              API Error: {error}. Make sure <code>python -m src.cli serve</code> is running.
            </div>
          )}

          {!data && !error && (
            <div className="p-12 text-center text-slate-500 text-sm">
              Loading dashboard...
            </div>
          )}

          {data && tab === "overview" && (
            <div className="space-y-5">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
                <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
                  <div className="text-xs font-medium text-slate-500">Registered Plots</div>
                  <div className="text-2xl font-bold mt-1">{data.plots?.length || 0}</div>
                </div>
                <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
                  <div className="text-xs font-medium text-slate-500">High Frost Plots</div>
                  <div className="text-2xl font-bold text-red-600 mt-1">
                    {(data.plots || []).filter((p) => p.latest_alert?.frost_tier === "High").length}
                  </div>
                </div>
                <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
                  <div className="text-xs font-medium text-slate-500">Heavy / Extreme Rain</div>
                  <div className="text-2xl font-bold text-amber-600 mt-1">
                    {(data.plots || []).filter((p) => ["heavy", "extreme"].includes(p.latest_alert?.rain_tier)).length}
                  </div>
                </div>
                <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
                  <div className="text-xs font-medium text-slate-500">Farmer Reports</div>
                  <div className="text-2xl font-bold text-emerald-700 mt-1">{data.reports?.length || 0}</div>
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

          {data && tab === "register" && <RegisterPlotPanel onRegistered={load} />}

          {data && tab === "phone" && (
            <PhoneSimulator
              alerts={data.alerts}
              selectedAlert={selectedAlert}
              onSelectAlert={setSelectedAlert}
              onReportSubmitted={load}
            />
          )}
        </main>
      </div>
    </div>
  );
}
