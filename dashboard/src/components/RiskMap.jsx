import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";

const FROST_COLORS = {
  High: "#dc2626",
  Medium: "#f59e0b",
  Low: "#16a34a",
};

const RAIN_COLORS = {
  extreme: "#7e22ce",
  heavy: "#dc2626",
  light: "#2563eb",
  none: "#16a34a",
};

export default function RiskMap({ plots }) {
  const [hazard, setHazard] = useState("frost");
  const mapRef = useRef(null);
  const instanceRef = useRef(null);
  const layerRef = useRef(null);

  useEffect(() => {
    if (!mapRef.current || instanceRef.current) return;
    const map = L.map(mapRef.current).setView([11.1, 76.95], 9);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(map);
    layerRef.current = L.layerGroup().addTo(map);
    instanceRef.current = map;

    return () => {
      map.remove();
      instanceRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!layerRef.current) return;
    layerRef.current.clearLayers();

    (plots || []).forEach((plot) => {
      const alert = plot.latest_alert;
      const tier =
        hazard === "frost"
          ? alert?.frost_tier || "Low"
          : alert?.rain_tier || "none";
      const color =
        hazard === "frost"
          ? FROST_COLORS[tier] || "#64748b"
          : RAIN_COLORS[tier] || "#64748b";

      const frostInfo = alert?.payload?.frost || {};
      const rainInfo = alert?.payload?.rain || {};
      const conf = alert?.confidence_overall || "N/A";

      const marker = L.circleMarker([plot.lat, plot.lon], {
        radius: 10,
        color: "#0f172a",
        weight: 1.5,
        fillColor: color,
        fillOpacity: 0.85,
      });

      marker.bindPopup(`
        <div style="min-width:200px;font-size:12px;">
          <strong>${plot.plot_name || plot.plot_id}</strong> (${plot.village})<br/>
          <span>Crop: ${plot.crop} (${plot.stage}) | Elev: ${plot.elevation_m}m</span><br/>
          <span>Frost: <b>${alert?.frost_tier || "N/A"}</b> (${frostInfo.adjusted_min_c ?? "?"}°C)</span><br/>
          <span>Rain: <b>${alert?.rain_tier || "N/A"}</b> (${rainInfo.total_24h_mm ?? 0}mm)</span><br/>
          <span>Confidence: ${conf} | ${plot.is_simulated ? "Simulated" : "Real"}</span>
        </div>
      `);
      marker.addTo(layerRef.current);
    });
  }, [plots, hazard]);

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div>
          <h2 className="text-lg font-semibold">Village & Plot Risk Map</h2>
          <p className="text-xs text-slate-500">
            Click any plot marker to inspect elevation-adjusted risk and confidence.
          </p>
        </div>
        <div className="inline-flex rounded-lg border border-slate-300 overflow-hidden text-sm">
          <button
            onClick={() => setHazard("frost")}
            className={`px-3 py-1.5 font-medium ${
              hazard === "frost"
                ? "bg-slate-900 text-white"
                : "bg-white text-slate-700 hover:bg-slate-100"
            }`}
          >
            Frost Risk
          </button>
          <button
            onClick={() => setHazard("rain")}
            className={`px-3 py-1.5 font-medium ${
              hazard === "rain"
                ? "bg-slate-900 text-white"
                : "bg-white text-slate-700 hover:bg-slate-100"
            }`}
          >
            Rain Risk
          </button>
        </div>
      </div>

      <div ref={mapRef} />

      <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-600">
        {hazard === "frost" ? (
          <>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-red-600 inline-block" /> High Frost
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-amber-500 inline-block" /> Medium Frost
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-green-600 inline-block" /> Low Frost
            </span>
          </>
        ) : (
          <>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-purple-700 inline-block" /> Extreme Rain (Safety)
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-red-600 inline-block" /> Heavy Rain
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-blue-600 inline-block" /> Light Rain
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-green-600 inline-block" /> None
            </span>
          </>
        )}
      </div>
    </div>
  );
}
