import React, { useState } from "react";
import {
  CROP_ACTIONS,
  getPlotFrostCategory,
  getPlotFrostScore,
  riskBadgeStyle,
} from "../utils/frostModel";

export default function FrostAnalysis({ plots }) {
  const list = plots || [];
  const [selectedId, setSelectedId] = useState(list[0]?.plot_id || "");
  const [whyOpen, setWhyOpen] = useState(true);

  const plot = list.find((p) => p.plot_id === selectedId) || list[0];
  if (!plot) {
    return (
      <div className="bg-white rounded-2xl border border-[#E4EAE2] p-8 text-center text-sm text-slate-500">
        No plots available for frost risk analysis.
      </div>
    );
  }

  const alert = plot.latest_alert;
  const frost = alert?.payload?.frost || {};
  const rf = alert?.payload?.reasoning?.frost || {};
  const category = getPlotFrostCategory(plot);
  const score = getPlotFrostScore(plot);
  const factors = frost.contributing_factors || [
    {
      factor: "Forecast minimum temperature",
      value: `${rf.forecast_min_c ?? "—"}°C (adjusted ${frost.adjusted_min_c ?? "—"}°C)`,
      impact: "neutral",
      detail: `Elevation offset ${rf.elevation_correction_c ?? 0}°C; cold-pocket ${rf.cold_pocket_correction_c ?? 0}°C.`,
    },
    {
      factor: "Wind & cloud cover",
      value: rf.cloud_wind_effect || "Assessed from Open-Meteo hourly night window",
      impact: "neutral",
      detail: "Clear, calm nights allow radiative cooling in sheltered hollows.",
    },
  ];

  const recommendedAction =
    CROP_ACTIONS[plot.crop]?.[category] ||
    alert?.message_en ||
    "Monitor night temperatures and prepare locally recommended frost covers.";

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-[#143322]">
            Explainable AI Frost-Risk Analysis
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Heuristic risk score (0–100) from forecast, terrain, and crop rules — not a calibrated probability.
          </p>
        </div>
        <select
          value={plot.plot_id}
          onChange={(e) => setSelectedId(e.target.value)}
          className="border border-[#DCE3DA] rounded-xl px-3 py-2 text-sm bg-[#FBFBF9]"
        >
          {list.map((p) => (
            <option key={p.plot_id} value={p.plot_id}>
              {p.plot_id} — {p.plot_name || p.village} ({p.crop})
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500 uppercase">
              Frost Risk Score
            </span>
            <span className={`px-3 py-1 rounded-full text-xs font-bold border ${riskBadgeStyle(category)}`}>
              {category}
            </span>
          </div>
          <div className="text-4xl font-black text-[#143322]">
            {score} <span className="text-base font-medium text-slate-400">/ 100</span>
          </div>
          <div className="w-full h-3 bg-slate-100 rounded-full overflow-hidden">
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
          <div className="text-xs text-slate-600 space-y-1 pt-2 border-t border-slate-100">
            <div><b>Adjusted Night Min:</b> {frost.adjusted_min_c ?? "—"}°C</div>
            <div><b>Crop Frost Threshold:</b> {frost.threshold_c ?? "—"}°C (unverified placeholder)</div>
            <div><b>Confidence:</b> {alert?.confidence_overall || "N/A"}</div>
          </div>
        </div>

        <div className="lg:col-span-2 space-y-4">
          <div className="bg-white rounded-2xl border border-[#E4EAE2] shadow-sm overflow-hidden">
            <button
              onClick={() => setWhyOpen(!whyOpen)}
              className="w-full px-5 py-4 flex items-center justify-between text-left bg-[#F6F8F5] hover:bg-[#EDF2EB] transition"
            >
              <div>
                <span className="text-sm font-bold text-[#143322]">WHY THIS ALERT?</span>
                <span className="ml-2 text-xs text-slate-500">
                  ({factors.length} contributing factors)
                </span>
              </div>
              <span className="text-xs font-semibold text-[#143322]">
                {whyOpen ? "Hide ▲" : "Show ▼"}
              </span>
            </button>
            {whyOpen && (
              <div className="p-5 divide-y divide-slate-100">
                {factors.map((item, idx) => (
                  <div key={idx} className="py-3 first:pt-0 last:pb-0 flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold text-[#143322]">
                        {item.factor}: <span className="font-bold">{item.value}</span>
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5">{item.detail}</p>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] font-semibold flex-shrink-0 ${
                        item.impact === "increases"
                          ? "bg-amber-100 text-amber-900"
                          : item.impact === "decreases"
                          ? "bg-emerald-100 text-emerald-900"
                          : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {item.impact === "increases"
                        ? "Increases risk"
                        : item.impact === "decreases"
                        ? "Reduces risk"
                        : "Neutral"}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-[#143322] text-white rounded-2xl p-5 shadow-sm space-y-2">
            <div className="text-xs uppercase tracking-wider text-lime-300 font-semibold">
              Recommended Preventive Action ({plot.crop} • {plot.stage})
            </div>
            <p className="text-sm leading-relaxed">{recommendedAction}</p>
          </div>
        </div>
      </div>
    </div>
  );
}
