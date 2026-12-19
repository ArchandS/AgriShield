import React, { useState } from "react";
import { submitReport } from "../api/client";

export default function ReportsPanel({ plots, reports, calibrations, onSubmitted }) {
  const [plotId, setPlotId] = useState(plots?.[0]?.plot_id || "P001");
  const [eventType, setEventType] = useState("");
  const [rawText, setRawText] = useState("");
  const [cropLoss, setCropLoss] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    setStatusMsg("");
    try {
      const res = await submitReport({
        plot_id: plotId,
        event: eventType,
        raw_text: rawText,
        crop_loss_est: cropLoss,
      });
      setStatusMsg(
        `Saved ${res.report.report_id} (${res.report.event}). Village ${res.calibration.village} report_count=${res.calibration.report_count}, active offset=${res.calibration.offset_c}°C`
      );
      setRawText("");
      setCropLoss("");
      onSubmitted();
    } catch (err) {
      setStatusMsg(`Error: ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  }

  function exportCsv() {
    const headers = [
      "report_id",
      "plot_id",
      "village",
      "event",
      "raw_text",
      "crop_loss_est",
      "is_simulated",
      "created_at",
    ];
    const rows = (reports || []).map((r) =>
      headers
        .map((h) => `"${String(r[h] ?? "").replace(/"/g, '""')}"`)
        .join(",")
    );
    const csv = [headers.join(","), ...rows].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "agrishield_reports.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <form
        onSubmit={handleSubmit}
        className="bg-white rounded-xl shadow-sm border border-slate-200 p-4 space-y-3"
      >
        <h2 className="text-lg font-semibold">Submit Farmer Feedback</h2>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Plot</label>
          <select
            value={plotId}
            onChange={(e) => setPlotId(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5 text-sm"
          >
            {(plots || []).map((p) => (
              <option key={p.plot_id} value={p.plot_id}>
                {p.plot_id} — {p.village} ({p.crop})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">
            Structured Event (optional if entering text)
          </label>
          <select
            value={eventType}
            onChange={(e) => setEventType(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5 text-sm"
          >
            <option value="">Auto-parse from text</option>
            <option value="frost_hit">frost_hit</option>
            <option value="waterlogging">waterlogging</option>
            <option value="no_damage">no_damage</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">
            Field Observation
          </label>
          <input
            type="text"
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="e.g. frost hit tomato seedlings at 5am"
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5 text-sm"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">
            Crop Loss Estimate (optional)
          </label>
          <input
            type="text"
            value={cropLoss}
            onChange={(e) => setCropLoss(e.target.value)}
            placeholder="e.g. 15% leaf scorch"
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5 text-sm"
          />
        </div>

        <button
          disabled={submitting}
          type="submit"
          className="w-full py-2 rounded-lg bg-emerald-700 text-white text-sm font-medium hover:bg-emerald-800 disabled:opacity-50"
        >
          {submitting ? "Submitting..." : "Submit Report & Calibrate"}
        </button>

        {statusMsg && (
          <p className="text-xs text-slate-700 bg-slate-100 p-2 rounded">{statusMsg}</p>
        )}
      </form>

      <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border border-slate-200 p-4 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Reports &amp; Village Calibration</h2>
          <button
            onClick={exportCsv}
            className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-medium hover:bg-slate-100"
          >
            Export CSV
          </button>
        </div>

        <div className="flex flex-wrap gap-2">
          {(calibrations || []).map((c) => (
            <div
              key={c.village}
              className="px-3 py-1.5 rounded-lg bg-slate-100 text-xs border border-slate-200"
            >
              <b>{c.village}</b>: {c.report_count} report(s), active offset{" "}
              <span className="font-mono">{c.offset_c}°C</span>
            </div>
          ))}
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full text-xs text-left">
            <thead className="bg-slate-100 text-slate-700 uppercase">
              <tr>
                <th className="px-3 py-2">Report</th>
                <th className="px-3 py-2">Plot / Village</th>
                <th className="px-3 py-2">Event</th>
                <th className="px-3 py-2">Observation</th>
                <th className="px-3 py-2">Loss Est.</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {(reports || []).length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-3 py-4 text-center text-slate-400">
                    No farmer reports yet.
                  </td>
                </tr>
              ) : (
                (reports || []).map((r) => (
                  <tr key={r.report_id}>
                    <td className="px-3 py-2 font-mono">{r.report_id}</td>
                    <td className="px-3 py-2">
                      {r.plot_id} ({r.village})
                    </td>
                    <td className="px-3 py-2 font-semibold">{r.event}</td>
                    <td className="px-3 py-2">{r.raw_text || "—"}</td>
                    <td className="px-3 py-2">{r.crop_loss_est || "—"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
