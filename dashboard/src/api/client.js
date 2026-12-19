const API_BASE =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export async function fetchDashboard() {
  const res = await fetch(`${API_BASE}/dashboard`);
  if (!res.ok) throw new Error(`Dashboard fetch failed: ${res.status}`);
  return res.json();
}

export async function submitReport(payload) {
  const res = await fetch(`${API_BASE}/reports`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Report submit failed: ${res.status}`);
  return res.json();
}

export async function registerPlot(payload) {
  const res = await fetch(`${API_BASE}/plots`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Plot registration failed: ${res.status}`);
  return res.json();
}

export async function triggerNightlyLocal() {
  const res = await fetch(`${API_BASE}/run-nightly`, { method: "POST" });
  if (!res.ok) throw new Error(`Nightly run failed: ${res.status}`);
  return res.json();
}

export function getAudioUrl(audioPath) {
  if (!audioPath) return "";
  if (audioPath.startsWith("http")) return audioPath;
  const parts = audioPath.replace(/\\/g, "/").split("/");
  const fname = parts[parts.length - 1];
  return `${API_BASE}/audio/${fname}`;
}
