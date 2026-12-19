import React from "react";

function badgeClass(tier) {
  const t = String(tier || "").toLowerCase();
  if (t === "high" || t === "heavy") return "bg-red-100 text-red-800";
  if (t === "extreme") return "bg-purple-100 text-purple-800";
  if (t === "medium" || t === "light") return "bg-amber-100 text-amber-800";
  return "bg-emerald-100 text-emerald-800";
}

export default function AlertsTable({ alerts, onSelectAlert }) {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-4">
      <h2 className="text-lg font-semibold mb-3">Tonight&apos;s Plot Alerts</h2>
      <div className="overflow-x-auto">
        <table className="min-w-full text-xs md:text-sm text-left">
          <thead className="bg-slate-100 text-slate-700 uppercase text-xs">
            <tr>
              <th className="px-3 py-2">Plot / Village</th>
              <th className="px-3 py-2">Frost</th>
              <th className="px-3 py-2">Rain</th>
              <th className="px-3 py-2">Confidence</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">English &amp; Tamil Message</th>
              <th className="px-3 py-2">Phone</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {(alerts || []).map((a) => (
              <tr key={a.alert_id} className="hover:bg-slate-50 align-top">
                <td className="px-3 py-2 whitespace-nowrap">
                  <div className="font-semibold">{a.plot_id}</div>
                  <div className="text-slate-500">{a.village}</div>
                  <span className="inline-block mt-1 px-1.5 py-0.5 text-[10px] rounded bg-slate-200 text-slate-700">
                    {a.is_simulated ? "Simulated" : "Real"}
                  </span>
                </td>
                <td className="px-3 py-2 whitespace-nowrap">
                  <span className={`px-2 py-0.5 rounded font-medium ${badgeClass(a.frost_tier)}`}>
                    {a.frost_tier} ({a.payload?.frost?.adjusted_min_c ?? "?"}°C)
                  </span>
                </td>
                <td className="px-3 py-2 whitespace-nowrap">
                  <span className={`px-2 py-0.5 rounded font-medium ${badgeClass(a.rain_tier)}`}>
                    {a.rain_tier} ({a.payload?.rain?.total_24h_mm ?? 0}mm)
                  </span>
                </td>
                <td className="px-3 py-2 whitespace-nowrap">
                  {a.confidence_overall}
                </td>
                <td className="px-3 py-2 whitespace-nowrap">
                  <span className="text-xs font-mono bg-slate-100 px-2 py-0.5 rounded">
                    {a.delivery_status}
                  </span>
                </td>
                <td className="px-3 py-2 max-w-md space-y-1">
                  <p className="text-slate-800">{a.message_en}</p>
                  <p className="text-indigo-800 font-medium">{a.message_ta}</p>
                </td>
                <td className="px-3 py-2 whitespace-nowrap">
                  <button
                    onClick={() => onSelectAlert(a)}
                    className="px-2.5 py-1 rounded bg-slate-900 text-white text-xs hover:bg-slate-700"
                  >
                    Open Phone
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
