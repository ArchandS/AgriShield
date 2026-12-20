import React, { useState } from "react";
import { submitReport } from "../api/client";
import { riskBadgeStyle } from "../utils/frostModel";

export default function AlertsTable({ alerts, onSelectAlert, onFeedbackSubmitted, demoMode }) {
  const [busyId, setBusyId] = useState("");
  const [feedbackMsg, setFeedbackMsg] = useState("");

  async function quickFeedback(alertObj, eventType, label) {
    if (demoMode) {
      setFeedbackMsg(`Demo Mode: "${label}" simulated for ${alertObj.plot_id}.`);
      return;
    }
    setBusyId(alertObj.alert_id);
    setFeedbackMsg("");
    try {
      await submitReport({
        plot_id: alertObj.plot_id,
        event: eventType,
        raw_text: `Alert ${alertObj.alert_id}: ${label}`,
      });
      setFeedbackMsg(`Saved "${label}" for ${alertObj.plot_id}.`);
      if (onFeedbackSubmitted) onFeedbackSubmitted();
    } catch (err) {
      setFeedbackMsg(`Error: ${err.message}`);
    } finally {
      setBusyId("");
    }
  }

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-[#E4EAE2] p-5 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-bold text-[#143322]">Alert Center &amp; Farmer Feedback</h2>
        {feedbackMsg && (
          <span className="text-xs bg-emerald-50 text-emerald-900 border border-emerald-200 px-3 py-1 rounded-full">
            {feedbackMsg}
          </span>
        )}
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full text-xs md:text-sm text-left">
          <thead className="bg-[#F6F8F5] text-slate-600 uppercase text-[11px]">
            <tr>
              <th className="px-3 py-2.5">Plot / Village</th>
              <th className="px-3 py-2.5">Frost Risk</th>
              <th className="px-3 py-2.5">Rain</th>
              <th className="px-3 py-2.5">Status</th>
              <th className="px-3 py-2.5">English &amp; Tamil Advisory</th>
              <th className="px-3 py-2.5">Actions &amp; Feedback</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(alerts || []).length === 0 ? (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-400 text-xs">
                  No alerts stored yet.
                </td>
              </tr>
            ) : (
              (alerts || []).map((a) => {
                const cat = a.payload?.frost?.risk_category || a.frost_tier;
                const score = a.payload?.frost?.risk_score;
                return (
                  <tr key={a.alert_id} className="hover:bg-[#FBFBF9] align-top">
                    <td className="px-3 py-3 whitespace-nowrap">
                      <div className="font-bold text-[#143322]">{a.plot_id}</div>
                      <div className="text-slate-500 text-xs">{a.village}</div>
                      <span className="inline-block mt-1 px-2 py-0.5 text-[10px] rounded-full bg-slate-100 text-slate-600">
                        {a.is_simulated ? "Simulated" : "Real"} • {a.confidence_overall} conf
                      </span>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${riskBadgeStyle(cat)}`}>
                        {cat} ({a.payload?.frost?.adjusted_min_c ?? "?"}°C)
                      </span>
                      {typeof score === "number" && (
                        <div className="text-[11px] text-slate-500 mt-1">Score: {score}/100</div>
                      )}
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap text-xs">
                      <span className="font-semibold capitalize">{a.rain_tier}</span>
                      <div className="text-slate-500">{a.payload?.rain?.total_24h_mm ?? 0} mm</div>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      <span className="text-[11px] font-mono bg-[#F6F8F5] px-2 py-0.5 rounded border border-[#E4EAE2]">
                        {a.delivery_status}
                      </span>
                    </td>
                    <td className="px-3 py-3 max-w-md space-y-1 text-xs">
                      <p className="text-slate-700">{a.message_en}</p>
                      <p className="text-[#143322] font-semibold">{a.message_ta}</p>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap space-y-1.5">
                      <button
                        onClick={() => onSelectAlert(a)}
                        className="w-full px-2.5 py-1.5 rounded-lg bg-[#143322] text-white text-[11px] font-semibold hover:bg-[#1E4A32]"
                      >
                        Tamil Voice / Phone
                      </button>
                      <div className="flex gap-1">
                        <button
                          disabled={busyId === a.alert_id}
                          onClick={() => quickFeedback(a, "frost_hit", "HAZARD OCCURRED")}
                          className="px-2 py-1 rounded bg-red-50 hover:bg-red-100 text-red-800 border border-red-200 text-[10px] font-bold"
                        >
                          Hazard
                        </button>
                        <button
                          disabled={busyId === a.alert_id}
                          onClick={() => quickFeedback(a, "no_damage", "NO DAMAGE OBSERVED")}
                          className="px-2 py-1 rounded bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 text-[10px] font-bold"
                        >
                          No Damage
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
