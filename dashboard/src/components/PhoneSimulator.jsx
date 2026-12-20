import React, { useEffect, useRef, useState } from "react";
import { getAudioUrl, submitReport } from "../api/client";

export default function PhoneSimulator({
  alerts,
  selectedAlert,
  onSelectAlert,
  onReportSubmitted,
}) {
  const active = selectedAlert || (alerts && alerts[0]) || null;
  const [phoneTab, setPhoneTab] = useState("sms"); // "sms" | "call"
  const [callState, setCallState] = useState("idle"); // "idle" | "ringing" | "active" | "ended"
  const [callSeconds, setCallSeconds] = useState(0);
  const [speechStatus, setSpeechStatus] = useState("");
  const [ivrStatus, setIvrStatus] = useState("");
  const timerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    };
  }, []);

  useEffect(() => {
    if (callState === "active") {
      setCallSeconds(0);
      timerRef.current = setInterval(() => {
        setCallSeconds((s) => s + 1);
      }, 1000);
    } else if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, [callState]);

  function speakTamil(alertObj) {
    if (!alertObj) return;
    if (!("speechSynthesis" in window)) {
      setSpeechStatus("Browser speech synthesis not supported; use WAV player below.");
      return;
    }
    window.speechSynthesis.cancel();

    const voices = window.speechSynthesis.getVoices();
    const tamilVoice = voices.find((v) =>
      v.lang.toLowerCase().startsWith("ta")
    );
    const indianEnVoice = voices.find((v) =>
      v.lang.toLowerCase().includes("en-in")
    );

    const utter = new SpeechSynthesisUtterance(
      tamilVoice ? alertObj.message_ta : alertObj.message_ta || alertObj.message_en
    );
    if (tamilVoice) {
      utter.voice = tamilVoice;
      utter.lang = tamilVoice.lang;
      setSpeechStatus(`Speaking Tamil (${tamilVoice.name})`);
    } else {
      utter.lang = "ta-IN";
      if (indianEnVoice) utter.voice = indianEnVoice;
      setSpeechStatus(
        "No OS Tamil (ta-IN) TTS voice installed; attempting ta-IN / fallback voice."
      );
    }
    utter.rate = 0.92;
    utter.onend = () => {
      setSpeechStatus((prev) =>
        prev.startsWith("Speaking") ? "Finished speaking Tamil alert." : prev
      );
    };
    window.speechSynthesis.speak(utter);
  }

  function stopSpeech() {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setSpeechStatus("Stopped.");
  }

  function startCall() {
    setPhoneTab("call");
    setIvrStatus("");
    setCallState("ringing");
  }

  function answerCall() {
    setCallState("active");
    if (active?.audio_path) {
      const audio = new Audio(getAudioUrl(active.audio_path));
      audio.volume = 0.35;
      audio.play().catch(() => {});
    }
    setTimeout(() => speakTamil(active), 500);
  }

  function endCall() {
    stopSpeech();
    setCallState("ended");
    setTimeout(() => setCallState("idle"), 1500);
  }

  async function handleIvrKey(eventType, label) {
    if (!active) return;
    setIvrStatus(`Sending "${label}"...`);
    try {
      await submitReport({
        plot_id: active.plot_id,
        event: eventType,
        raw_text: `IVR keypad report: ${label}`,
      });
      setIvrStatus(`Recorded "${label}" for ${active.plot_id}.`);
      if (onReportSubmitted) onReportSubmitted();
    } catch (err) {
      setIvrStatus(`Error: ${err.message}`);
    }
  }

  const fmtTime = (s) =>
    `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      {/* Left controls */}
      <div className="lg:col-span-5 bg-white rounded-2xl shadow-sm border border-slate-200 p-5 space-y-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Farmer Phone &amp; Voice Simulator
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Preview Tamil SMS, listen to Tamil voice output, or test an incoming IVR call.
          </p>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1.5">
            Select Plot Alert
          </label>
          <select
            value={active?.alert_id || ""}
            onChange={(e) => {
              const found = (alerts || []).find((a) => a.alert_id === e.target.value);
              if (found) onSelectAlert(found);
            }}
            className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
          >
            {(alerts || []).map((a) => (
              <option key={a.alert_id} value={a.alert_id}>
                {a.plot_id} — {a.village} (Frost: {a.frost_tier}, Rain: {a.rain_tier})
              </option>
            ))}
          </select>
        </div>

        {active && (
          <div className="text-xs text-slate-600 space-y-1.5 bg-slate-50 p-3.5 rounded-xl border border-slate-200">
            <div><span className="font-semibold text-slate-800">Alert ID:</span> {active.alert_id}</div>
            <div><span className="font-semibold text-slate-800">SMS Channel:</span> {active.delivery_channel} ({active.delivery_status})</div>
            <div><span className="font-semibold text-slate-800">Voice Call Status:</span> {active.payload?.voice_call_status || "SIMULATED_CALL_READY"}</div>
            <div><span className="font-semibold text-slate-800">Audio Note:</span> {active.voice_note}</div>
          </div>
        )}

        <div className="flex flex-wrap gap-2 pt-1">
          <button
            onClick={() => speakTamil(active)}
            disabled={!active}
            className="px-3.5 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700 disabled:opacity-50"
          >
            Speak Tamil Voice (ta-IN)
          </button>
          <button
            onClick={stopSpeech}
            className="px-3 py-2 rounded-xl border border-slate-300 text-slate-700 text-xs font-semibold hover:bg-slate-100"
          >
            Stop Voice
          </button>
          <button
            onClick={startCall}
            disabled={!active}
            className="px-3.5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700 disabled:opacity-50"
          >
            Simulate Incoming Call
          </button>
        </div>

        {speechStatus && (
          <p className="text-xs text-indigo-800 bg-indigo-50 border border-indigo-200 px-3 py-2 rounded-xl">
            {speechStatus}
          </p>
        )}
      </div>

      {/* Right phone frame */}
      <div className="lg:col-span-7 flex justify-center">
        <div className="w-full max-w-sm bg-slate-950 text-slate-100 rounded-[2.2rem] p-5 shadow-2xl border-[5px] border-slate-800 space-y-4">
          <div className="flex items-center justify-between text-[11px] text-slate-400 px-1">
            <span className="font-medium">AgriShield Mobile</span>
            <span>SIMULATED PHONE</span>
          </div>

          <div className="grid grid-cols-2 bg-slate-900 p-1 rounded-xl border border-slate-800 text-xs font-semibold">
            <button
              onClick={() => setPhoneTab("sms")}
              className={`py-1.5 rounded-lg transition ${
                phoneTab === "sms" ? "bg-slate-700 text-white" : "text-slate-400"
              }`}
            >
              SMS &amp; Audio
            </button>
            <button
              onClick={() => setPhoneTab("call")}
              className={`py-1.5 rounded-lg transition ${
                phoneTab === "call" ? "bg-emerald-600 text-white" : "text-slate-400"
              }`}
            >
              Voice Call (IVR)
            </button>
          </div>

          {!active ? (
            <p className="text-sm text-slate-400 py-12 text-center">
              Run the nightly pipeline to generate alerts.
            </p>
          ) : phoneTab === "sms" ? (
            <div className="space-y-3">
              <div className="bg-emerald-950/70 border border-emerald-700/70 rounded-2xl p-3.5 space-y-1.5">
                <div className="text-[11px] uppercase tracking-wider text-emerald-300 font-semibold">
                  Tamil SMS • {active.plot_id} ({active.village})
                </div>
                <p className="text-sm leading-relaxed text-white">{active.message_ta}</p>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-3.5 space-y-1">
                <div className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                  English Reference
                </div>
                <p className="text-xs leading-relaxed text-slate-300">{active.message_en}</p>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-3.5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                    Alert Chime / Audio
                  </span>
                  <button
                    onClick={() => speakTamil(active)}
                    className="text-[11px] font-semibold text-indigo-300 hover:text-indigo-200"
                  >
                    Read Aloud (TA)
                  </button>
                </div>
                {active.audio_path ? (
                  <audio
                    key={active.audio_path}
                    controls
                    className="w-full h-9"
                    src={getAudioUrl(active.audio_path)}
                  />
                ) : (
                  <p className="text-xs text-slate-400">No audio file attached.</p>
                )}
              </div>
            </div>
          ) : (
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-5 text-center min-h-[340px] flex flex-col justify-between">
              <div className="space-y-1 pt-2">
                <div className="text-[11px] uppercase tracking-widest text-emerald-400 font-semibold">
                  {callState === "ringing"
                    ? "Incoming Advisory Call..."
                    : callState === "active"
                    ? `Connected • ${fmtTime(callSeconds)}`
                    : callState === "ended"
                    ? "Call Ended"
                    : "Voice Call Ready"}
                </div>
                <div className="text-lg font-bold text-white">AgriShield Voice</div>
                <div className="text-xs text-slate-400">
                  {active.plot_id} • {active.village} ({active.frost_tier} Frost)
                </div>
              </div>

              {callState === "idle" && (
                <div className="space-y-3 py-4">
                  <p className="text-xs text-slate-400">
                    Simulate an automated Tamil voice call to the farmer&apos;s basic phone.
                  </p>
                  <button
                    onClick={startCall}
                    className="px-5 py-2.5 rounded-full bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
                  >
                    Ring Farmer Phone
                  </button>
                </div>
              )}

              {callState === "ringing" && (
                <div className="flex justify-center gap-6 py-4">
                  <button
                    onClick={endCall}
                    className="px-5 py-3 rounded-full bg-red-600 hover:bg-red-500 text-white text-xs font-semibold"
                  >
                    Decline
                  </button>
                  <button
                    onClick={answerCall}
                    className="px-5 py-3 rounded-full bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold animate-pulse"
                  >
                    Answer
                  </button>
                </div>
              )}

              {callState === "active" && (
                <div className="space-y-3 text-left">
                  <div className="bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs text-slate-200">
                    <div className="text-[10px] uppercase text-emerald-400 mb-1 font-semibold">
                      Tamil Voice Script
                    </div>
                    {active.message_ta}
                  </div>
                  <div className="text-[11px] text-slate-400 text-center">
                    IVR Feedback: Press a key to report
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <button
                      onClick={() => handleIvrKey("frost_hit", "1: Frost Hit")}
                      className="py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold"
                    >
                      1: Frost Hit
                    </button>
                    <button
                      onClick={() => handleIvrKey("no_damage", "2: Safe")}
                      className="py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold"
                    >
                      2: Safe
                    </button>
                  </div>
                  {ivrStatus && (
                    <p className="text-[11px] text-emerald-300 text-center">{ivrStatus}</p>
                  )}
                  <button
                    onClick={endCall}
                    className="w-full py-2.5 rounded-full bg-red-600 hover:bg-red-500 text-white text-xs font-semibold"
                  >
                    End Call
                  </button>
                </div>
              )}

              {callState === "ended" && (
                <p className="text-xs text-slate-400 py-8">Call disconnected.</p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
