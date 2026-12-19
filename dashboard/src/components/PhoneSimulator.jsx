import React from "react";
import { getAudioUrl } from "../api/client";

export default function PhoneSimulator({ alerts, selectedAlert, onSelectAlert }) {
  const active = selectedAlert || (alerts && alerts[0]) || null;

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-start">
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-4 space-y-3">
        <h2 className="text-lg font-semibold">Select Simulated Farmer Alert</h2>
        <select
          value={active?.alert_id || ""}
          onChange={(e) => {
            const found = (alerts || []).find((a) => a.alert_id === e.target.value);
            if (found) onSelectAlert(found);
          }}
          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
        >
          {(alerts || []).map((a) => (
            <option key={a.alert_id} value={a.alert_id}>
              {a.plot_id} — {a.village} (Frost: {a.frost_tier}, Rain: {a.rain_tier})
            </option>
          ))}
        </select>
        {active && (
          <div className="text-xs text-slate-600 space-y-1 bg-slate-50 p-3 rounded-lg border">
            <div><b>Alert ID:</b> {active.alert_id}</div>
            <div><b>Channel:</b> {active.delivery_channel} ({active.delivery_status})</div>
            <div><b>Voice Note:</b> {active.voice_note}</div>
          </div>
        )}
      </div>

      {/* Basic feature-phone frame */}
      <div className="mx-auto w-full max-w-sm bg-slate-900 text-slate-100 rounded-3xl p-5 shadow-xl border-4 border-slate-700 space-y-4">
        <div className="flex items-center justify-between text-xs text-slate-400">
          <span>SIMULATED BASIC PHONE</span>
          <span>AgriShield SMS</span>
        </div>

        {active ? (
          <>
            <div className="bg-emerald-950/60 border border-emerald-700 rounded-xl p-3 space-y-2">
              <div className="text-[11px] uppercase tracking-wider text-emerald-300">
                Tamil SMS ({active.plot_id} • {active.village})
              </div>
              <p className="text-sm leading-relaxed text-white">{active.message_ta}</p>
            </div>

            <div className="bg-slate-800 border border-slate-700 rounded-xl p-3 space-y-1">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                English Reference
              </div>
              <p className="text-xs leading-relaxed text-slate-200">{active.message_en}</p>
            </div>

            <div className="bg-slate-800 border border-slate-700 rounded-xl p-3 space-y-2">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Voice Alert Playback
              </div>
              {active.audio_path ? (
                <audio
                  key={active.audio_path}
                  controls
                  className="w-full"
                  src={getAudioUrl(active.audio_path)}
                />
              ) : (
                <p className="text-xs text-slate-400">No audio file attached.</p>
              )}
            </div>
          </>
        ) : (
          <p className="text-sm text-slate-400 py-8 text-center">
            Run the nightly pipeline to generate alerts.
          </p>
        )}
      </div>
    </div>
  );
}
