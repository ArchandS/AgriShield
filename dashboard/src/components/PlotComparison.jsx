import React, { useState } from "react";
import { getPlotFrostCategory, getPlotFrostScore, riskBadgeStyle } from "../utils/frostModel";

function PlotStatCard({ label, plot }) {
  if (!plot) return null;
  const f = plot.latest_alert?.payload?.frost || {};
  const rf = plot.latest_alert?.payload?.reasoning?.frost || {};
  const cat = getPlotFrostCategory(plot);
  const score = getPlotFrostScore(plot);
  const conf = plot.latest_alert?.confidence_overall || "N/A";

  return (
    <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm space-y-4">
      <div className="flex items-start justify-between gap-2">
        <div>
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[#4A6B57]">
            {label} • {plot.village}
          </span>
          <h3 className="text-base font-bold text-[#143322]">
            {plot.plot_name || plot.plot_id}
          </h3>
          <p className="text-xs text-slate-500">
            {plot.crop} ({plot.stage}) • {plot.cold_pocket ? "Cold Pocket" : "Open Slope"}
          </p>
        </div>
        <span className={`px-2.5 py-1 rounded-full text-xs font-bold border ${riskBadgeStyle(cat)}`}>
          {cat}
        </span>
      </div>

      {/* Risk score bar */}
      <div>
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-600 font-medium">Frost Risk Score</span>
          <span className="font-bold text-[#143322]">{score} / 100</span>
        </div>
        <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
          <div
            className={`h-full rounded-full ${
              score >= 80
                ? "bg-rose-800"
                : score >= 60
                ? "bg-red-500"
                : score >= 35
                ? "bg-amber-500"
                : "bg-emerald-600"
            }`}
            style={{ width: `${score}%` }}
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2.5 text-xs">
        <div className="bg-[#F6F8F5] rounded-xl p-2.5">
          <div className="text-slate-500">Elevation</div>
          <div className="font-bold text-[#143322] text-sm">{plot.elevation_m} m</div>
        </div>
        <div className="bg-[#F6F8F5] rounded-xl p-2.5">
          <div className="text-slate-500">Adjusted Min Temp</div>
          <div className="font-bold text-[#143322] text-sm">
            {f.adjusted_min_c ?? "—"}°C
          </div>
        </div>
        <div className="bg-[#F6F8F5] rounded-xl p-2.5">
          <div className="text-slate-500">Forecast Min (Grid)</div>
          <div className="font-semibold text-slate-800">{rf.forecast_min_c ?? "—"}°C</div>
        </div>
        <div className="bg-[#F6F8F5] rounded-xl p-2.5">
          <div className="text-slate-500">Humidity / Wind</div>
          <div className="font-semibold text-slate-800">
            {f.humidity_pct ?? "—"}% / {f.wind_speed_kmh ?? "—"} km/h
          </div>
        </div>
        <div className="bg-[#F6F8F5] rounded-xl p-2.5 col-span-2 flex justify-between items-center">
          <span className="text-slate-500">Prediction Confidence</span>
          <span className="font-bold text-[#143322]">{conf}</span>
        </div>
      </div>
    </div>
  );
}

export default function PlotComparison({ plots }) {
  const list = plots || [];
  const [plotAId, setPlotAId] = useState(list[0]?.plot_id || "");
  const [plotBId, setPlotBId] = useState(list[1]?.plot_id || list[0]?.plot_id || "");

  const plotA = list.find((p) => p.plot_id === plotAId) || list[0];
  const plotB = list.find((p) => p.plot_id === plotBId) || list[1] || list[0];

  const tempA = plotA?.latest_alert?.payload?.frost?.adjusted_min_c;
  const tempB = plotB?.latest_alert?.payload?.frost?.adjusted_min_c;
  const scoreA = getPlotFrostScore(plotA);
  const scoreB = getPlotFrostScore(plotB);
  const elevDiff = plotA && plotB ? Math.round(plotA.elevation_m - plotB.elevation_m) : 0;

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm">
        <h2 className="text-base font-bold text-[#143322]">
          Plot-to-Plot Microclimate Comparison
        </h2>
        <p className="text-xs text-slate-500 mt-0.5 mb-4">
          Compare two plots side-by-side to see how elevation and cold-air drainage change frost risk under the same regional forecast.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Plot A</label>
            <select
              value={plotA?.plot_id || ""}
              onChange={(e) => setPlotAId(e.target.value)}
              className="w-full border border-[#DCE3DA] rounded-xl px-3 py-2 text-sm bg-[#FBFBF9]"
            >
              {list.map((p) => (
                <option key={p.plot_id} value={p.plot_id}>
                  {p.plot_id} — {p.plot_name || p.village} ({p.elevation_m}m, {p.crop})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Plot B</label>
            <select
              value={plotB?.plot_id || ""}
              onChange={(e) => setPlotBId(e.target.value)}
              className="w-full border border-[#DCE3DA] rounded-xl px-3 py-2 text-sm bg-[#FBFBF9]"
            >
              {list.map((p) => (
                <option key={p.plot_id} value={p.plot_id}>
                  {p.plot_id} — {p.plot_name || p.village} ({p.elevation_m}m, {p.crop})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {plotA && plotB && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <PlotStatCard label="Plot A" plot={plotA} />
            <PlotStatCard label="Plot B" plot={plotB} />
          </div>

          <div className="bg-[#143322] text-white rounded-2xl p-5 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-wider text-lime-300 font-semibold">
                Microclimate Difference Summary
              </div>
              <p className="text-sm mt-1 text-slate-100">
                <b>{plotA.plot_name || plotA.plot_id}</b> is{" "}
                <b>{Math.abs(elevDiff)}m {elevDiff >= 0 ? "higher" : "lower"}</b> than{" "}
                <b>{plotB.plot_name || plotB.plot_id}</b>
                {typeof tempA === "number" && typeof tempB === "number"
                  ? ` and ${(tempA - tempB).toFixed(1)}°C ${tempA <= tempB ? "colder" : "warmer"} overnight.`
                  : "."}
              </p>
            </div>
            <div className="flex gap-4 flex-shrink-0">
              <div className="bg-white/10 rounded-xl px-4 py-2 text-center">
                <div className="text-[11px] text-slate-300">Score Delta</div>
                <div className="text-lg font-bold text-lime-300">
                  {scoreA - scoreB >= 0 ? `+${scoreA - scoreB}` : scoreA - scoreB} pts
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
