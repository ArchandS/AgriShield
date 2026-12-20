import React from "react";

export default function WeatherMonitor({ forecastStatus, plots, onRefresh }) {
  const status = forecastStatus || {};
  const lastUpdated = status.last_updated ? new Date(status.last_updated) : null;
  const ageHours = lastUpdated
    ? Math.max(0, (Date.now() - lastUpdated.getTime()) / 3600000)
    : null;
  const isStale = ageHours === null || ageHours > 24;

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-[#143322]">
            Forecast Freshness &amp; Confidence Monitor
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Tracks Open-Meteo data availability, freshness, and confidence before issuing advisories.
          </p>
        </div>
        <button
          onClick={onRefresh}
          className="px-4 py-2 rounded-xl bg-[#143322] text-white text-xs font-semibold hover:bg-[#1D4830]"
        >
          Safe Retry / Refresh
        </button>
      </div>

      {(!status.available || isStale) && (
        <div className="p-4 rounded-2xl bg-amber-50 border border-amber-300 text-amber-950 text-xs space-y-1">
          <div className="font-bold">Forecast Freshness Warning</div>
          <p>
            {!status.available
              ? "No live forecast predictions have been generated yet. Last known predictions are preserved safely."
              : `Latest forecast is ${ageHours.toFixed(1)} hours old (>24h). Trigger a fresh run or verify connectivity.`}
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
          <div className="text-xs text-slate-500">Weather Data Source</div>
          <div className="text-sm font-bold text-[#143322] mt-1">
            {status.data_source || "Unavailable"}
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
          <div className="text-xs text-slate-500">Last Forecast Timestamp</div>
          <div className="text-sm font-bold text-[#143322] mt-1">
            {lastUpdated ? lastUpdated.toLocaleString() : "Not available"}
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
          <div className="text-xs text-slate-500">Forecast Freshness</div>
          <div className="mt-1">
            <span
              className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                !status.available
                  ? "bg-slate-100 text-slate-700"
                  : isStale
                  ? "bg-amber-100 text-amber-900"
                  : "bg-emerald-100 text-emerald-900"
              }`}
            >
              {!status.available
                ? "Unavailable"
                : isStale
                ? `Stale (${ageHours.toFixed(1)}h old)`
                : `Fresh (${ageHours.toFixed(1)}h old)`}
            </span>
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
          <div className="text-xs text-slate-500">Last Successful Prediction</div>
          <div className="text-sm font-bold text-[#143322] mt-1">
            {status.last_prediction
              ? new Date(status.last_prediction).toLocaleString()
              : "None yet"}
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
          <div className="text-xs text-slate-500">Prediction Confidence</div>
          <div className="text-sm font-bold text-[#143322] mt-1">
            {status.confidence || "Low"}
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm">
          <div className="text-xs text-slate-500">Data Availability Status</div>
          <div className="text-sm font-bold text-emerald-700 mt-1">
            {status.available ? "Available" : "Pending First Run"}
          </div>
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm">
        <h3 className="text-sm font-bold text-[#143322] mb-3">
          Plot-Level Forecast Snapshot
        </h3>
        <div className="overflow-x-auto">
          <table className="min-w-full text-xs text-left">
            <thead className="bg-[#F6F8F5] text-slate-600 uppercase">
              <tr>
                <th className="px-3 py-2">Plot</th>
                <th className="px-3 py-2">Grid Min</th>
                <th className="px-3 py-2">Adjusted Min</th>
                <th className="px-3 py-2">Rain 24h</th>
                <th className="px-3 py-2">Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(plots || []).map((p) => {
                const f = p.latest_alert?.payload?.frost || {};
                const rf = p.latest_alert?.payload?.reasoning?.frost || {};
                const r = p.latest_alert?.payload?.rain || {};
                return (
                  <tr key={p.plot_id}>
                    <td className="px-3 py-2 font-semibold text-[#143322]">
                      {p.plot_id} ({p.village})
                    </td>
                    <td className="px-3 py-2">{rf.forecast_min_c ?? "—"}°C</td>
                    <td className="px-3 py-2 font-bold">{f.adjusted_min_c ?? "—"}°C</td>
                    <td className="px-3 py-2">{r.total_24h_mm ?? 0} mm</td>
                    <td className="px-3 py-2">{p.latest_alert?.confidence_overall || "N/A"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
