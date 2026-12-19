import React, { useState } from "react";
import { registerPlot } from "../api/client";

const VILLAGE_DEFAULTS = {
  Ooty: { lat: 11.4102, lon: 76.695, elevation_m: 2240 },
  Coonoor: { lat: 11.353, lon: 76.7959, elevation_m: 1850 },
  Kotagiri: { lat: 11.4216, lon: 76.8617, elevation_m: 1793 },
  Kodaikanal: { lat: 10.2381, lon: 77.4892, elevation_m: 2133 },
  Valparai: { lat: 10.327, lon: 76.9554, elevation_m: 1193 },
};

export default function RegisterPlotPanel({ onRegistered }) {
  const [farmerId, setFarmerId] = useState("F012");
  const [farmerName, setFarmerName] = useState("Karthik V. (Simulated)");
  const [phone, setPhone] = useState("+919000000112");
  const [village, setVillage] = useState("Ooty");
  const [plotName, setPlotName] = useState("New Valley Plot");
  const [lat, setLat] = useState(11.4102);
  const [lon, setLon] = useState(76.695);
  const [elevation, setElevation] = useState(2350);
  const [crop, setCrop] = useState("tomato");
  const [stage, setStage] = useState("seedling");
  const [slopeDeg, setSlopeDeg] = useState(8);
  const [coldPocket, setColdPocket] = useState(true);
  const [lowLying, setLowLying] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  function handleVillageChange(v) {
    setVillage(v);
    const d = VILLAGE_DEFAULTS[v];
    if (d) {
      setLat(d.lat);
      setLon(d.lon);
      setElevation(d.elevation_m);
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      const res = await registerPlot({
        farmer_id: farmerId,
        farmer_name: farmerName,
        phone_simulated: phone,
        village,
        plot_name: plotName,
        lat: Number(lat),
        lon: Number(lon),
        elevation_m: Number(elevation),
        grid_elevation_m: VILLAGE_DEFAULTS[village]?.elevation_m || Number(elevation),
        crop,
        stage,
        slope_deg: Number(slopeDeg),
        cold_pocket: coldPocket,
        low_lying: lowLying,
        is_simulated: true,
      });
      setMsg(
        `Registered plot ${res.plot.plot_id} (${res.plot.village}, ${res.plot.crop}/${res.plot.stage}). Click "Run Nightly" in the header to generate its alert.`
      );
      onRegistered();
    } catch (err) {
      setMsg(`Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-white rounded-xl shadow-sm border border-slate-200 p-5 max-w-2xl space-y-4"
    >
      <div>
        <h2 className="text-lg font-semibold">Register New Simulated Plot</h2>
        <p className="text-xs text-slate-500">
          Adds a farmer &amp; plot via POST /plots. Use synthetic phone numbers only.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Farmer ID</label>
          <input
            value={farmerId}
            onChange={(e) => setFarmerId(e.target.value)}
            required
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Farmer Name</label>
          <input
            value={farmerName}
            onChange={(e) => setFarmerName(e.target.value)}
            required
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Simulated Phone</label>
          <input
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            required
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Village</label>
          <select
            value={village}
            onChange={(e) => handleVillageChange(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          >
            {Object.keys(VILLAGE_DEFAULTS).map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Plot Name</label>
          <input
            value={plotName}
            onChange={(e) => setPlotName(e.target.value)}
            required
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Elevation (m)</label>
          <input
            type="number"
            value={elevation}
            onChange={(e) => setElevation(e.target.value)}
            required
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Crop</label>
          <select
            value={crop}
            onChange={(e) => setCrop(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          >
            {["tomato", "potato", "carrot", "tea", "cabbage", "beans"].map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Growth Stage</label>
          <select
            value={stage}
            onChange={(e) => setStage(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          >
            {["seedling", "vegetative", "flowering", "harvest"].map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Latitude</label>
          <input
            type="number"
            step="0.0001"
            value={lat}
            onChange={(e) => setLat(e.target.value)}
            required
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Longitude</label>
          <input
            type="number"
            step="0.0001"
            value={lon}
            onChange={(e) => setLon(e.target.value)}
            required
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Slope (deg)</label>
          <input
            type="number"
            value={slopeDeg}
            onChange={(e) => setSlopeDeg(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5"
          />
        </div>
        <div className="flex items-center gap-4 pt-5 text-xs">
          <label className="inline-flex items-center gap-1.5">
            <input
              type="checkbox"
              checked={coldPocket}
              onChange={(e) => setColdPocket(e.target.checked)}
            />
            Cold Pocket
          </label>
          <label className="inline-flex items-center gap-1.5">
            <input
              type="checkbox"
              checked={lowLying}
              onChange={(e) => setLowLying(e.target.checked)}
            />
            Low-lying
          </label>
        </div>
      </div>

      <button
        type="submit"
        disabled={saving}
        className="px-4 py-2 rounded-lg bg-slate-900 text-white text-sm font-semibold hover:bg-slate-800 disabled:opacity-50"
      >
        {saving ? "Registering..." : "Register Plot"}
      </button>

      {msg && <p className="text-xs bg-slate-100 text-slate-800 p-2.5 rounded">{msg}</p>}
    </form>
  );
}
