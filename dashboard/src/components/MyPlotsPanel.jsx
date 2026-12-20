import React, { useState } from "react";
import RegisterPlotPanel from "./RegisterPlotPanel";
import { getPlotFrostCategory, getPlotFrostScore, riskBadgeStyle } from "../utils/frostModel";

export default function MyPlotsPanel({ plots, onRegistered, onInspectPlot, onComparePlot }) {
  const [showForm, setShowForm] = useState(false);

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-[#143322]">My Farm Plots ({(plots || []).length})</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Each plot tracks its own elevation, terrain drainage, crop stage, and frost risk score.
          </p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 rounded-xl bg-[#143322] hover:bg-[#1E4A32] text-white text-xs font-semibold"
        >
          {showForm ? "Close Registration Form" : "+ Register New Plot"}
        </button>
      </div>

      {showForm && (
        <RegisterPlotPanel
          onRegistered={() => {
            setShowForm(false);
            onRegistered();
          }}
        />
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {(plots || []).map((p) => {
          const cat = getPlotFrostCategory(p);
          const score = getPlotFrostScore(p);
          const frost = p.latest_alert?.payload?.frost || {};
          return (
            <div
              key={p.plot_id}
              className="bg-white rounded-2xl border border-[#E4EAE2] p-4 shadow-sm flex flex-col justify-between space-y-3 hover:border-[#94B49F] transition"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-[11px] font-semibold uppercase text-[#4A6B57]">
                    {p.plot_id} • {p.village}
                  </div>
                  <h3 className="text-sm font-bold text-[#143322]">
                    {p.plot_name || p.plot_id}
                  </h3>
                  <div className="text-xs text-slate-500">
                    {p.crop} ({p.stage}) • {p.elevation_m} m
                  </div>
                </div>
                <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${riskBadgeStyle(cat)}`}>
                  {cat}
                </span>
              </div>

              <div className="grid grid-cols-3 gap-2 text-center bg-[#F6F8F5] rounded-xl p-2.5 text-xs">
                <div>
                  <div className="text-[10px] text-slate-500">Score</div>
                  <div className="font-bold text-[#143322]">{score}/100</div>
                </div>
                <div>
                  <div className="text-[10px] text-slate-500">Min Temp</div>
                  <div className="font-bold text-[#143322]">{frost.adjusted_min_c ?? "—"}°C</div>
                </div>
                <div>
                  <div className="text-[10px] text-slate-500">Terrain</div>
                  <div className="font-semibold text-slate-700">
                    {p.cold_pocket ? "Cold Pocket" : "Slope"}
                  </div>
                </div>
              </div>

              <div className="flex gap-2 pt-1">
                <button
                  onClick={() => onInspectPlot(p)}
                  className="flex-1 py-1.5 rounded-xl bg-[#F6F8F5] hover:bg-[#E7EFE4] text-[#143322] text-xs font-semibold"
                >
                  Why This Alert?
                </button>
                <button
                  onClick={() => onComparePlot(p)}
                  className="flex-1 py-1.5 rounded-xl border border-[#DCE3DA] hover:bg-slate-50 text-slate-700 text-xs font-semibold"
                >
                  Compare
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
