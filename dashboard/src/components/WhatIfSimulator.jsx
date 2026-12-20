import React, { useState } from "react";
import {
  calculateWhatIfFrost,
  getPlotFrostScore,
  riskBadgeStyle,
} from "../utils/frostModel";

export default function WhatIfSimulator({ plots }) {
  const baseline = (plots && plots[0]) || null;
  const [crop, setCrop] = useState(baseline?.crop || "tomato");
  const [stage, setStage] = useState(baseline?.stage || "seedling");
  const [elevation, setElevation] = useState(baseline?.elevation_m || 2470);
  const [minTemp, setMinTemp] = useState(7.0);
  const [humidity, setHumidity] = useState(91);
  const [wind, setWind] = useState(2.5);
  const [coldPocket, setColdPocket] = useState(true);
  const [result, setResult] = useState(() =>
    calculateWhatIfFrost({
      crop: baseline?.crop || "tomato",
      stage: baseline?.stage || "seedling",
      elevationM: baseline?.elevation_m || 2470,
      gridElevationM: baseline?.grid_elevation_m || 2160,
      minTempC: 7.0,
      humidityPct: 91,
      windKmh: 2.5,
      coldPocket: true,
    })
  );

  function handleCalculate(e) {
    e.preventDefault();
    setResult(
      calculateWhatIfFrost({
        crop,
        stage,
        elevationM: Number(elevation),
        gridElevationM: baseline?.grid_elevation_m || 2160,
        minTempC: Number(minTemp),
        humidityPct: Number(humidity),
        windKmh: Number(wind),
        coldPocket,
      })
    );
  }

  const baselineScore = baseline ? getPlotFrostScore(baseline) : null;

  return (
    <div className="space-y-5">
      <div className="bg-amber-50 border border-amber-300 text-amber-950 rounded-2xl px-4 py-3 text-xs font-semibold flex items-center justify-between">
        <span>
          SIMULATED INPUTS — NOT A REAL FORECAST. Adjust parameters below to test plot sensitivity.
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <form
          onSubmit={handleCalculate}
          className="lg:col-span-5 bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm space-y-3.5 text-sm"
        >
          <h2 className="text-base font-bold text-[#143322]">What-If Plot Simulator</h2>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Crop</label>
              <select
                value={crop}
                onChange={(e) => setCrop(e.target.value)}
                className="w-full border border-[#DCE3DA] rounded-xl px-2.5 py-1.5 bg-[#FBFBF9]"
              >
                {["tomato", "potato", "carrot", "tea", "cabbage", "beans"].map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Growth Stage</label>
              <select
                value={stage}
                onChange={(e) => setStage(e.target.value)}
                className="w-full border border-[#DCE3DA] rounded-xl px-2.5 py-1.5 bg-[#FBFBF9]"
              >
                {["seedling", "vegetative", "flowering", "harvest"].map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">
              Plot Elevation: <b>{elevation} m</b>
            </label>
            <input
              type="range"
              min="1000"
              max="2600"
              step="10"
              value={elevation}
              onChange={(e) => setElevation(Number(e.target.value))}
              className="w-full accent-[#143322]"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">
              Forecast Min Temperature: <b>{minTemp}°C</b>
            </label>
            <input
              type="range"
              min="-2"
              max="16"
              step="0.5"
              value={minTemp}
              onChange={(e) => setMinTemp(Number(e.target.value))}
              className="w-full accent-[#143322]"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">
              Relative Humidity: <b>{humidity}%</b>
            </label>
            <input
              type="range"
              min="30"
              max="100"
              step="1"
              value={humidity}
              onChange={(e) => setHumidity(Number(e.target.value))}
              className="w-full accent-[#143322]"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">
              Wind Speed: <b>{wind} km/h</b>
            </label>
            <input
              type="range"
              min="0"
              max="30"
              step="0.5"
              value={wind}
              onChange={(e) => setWind(Number(e.target.value))}
              className="w-full accent-[#143322]"
            />
          </div>

          <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={coldPocket}
              onChange={(e) => setColdPocket(e.target.checked)}
            />
            Low-lying cold-air drainage pocket
          </label>

          <button
            type="submit"
            className="w-full py-2.5 rounded-xl bg-[#143322] hover:bg-[#1E4A32] text-white text-xs font-bold tracking-wide"
          >
            CALCULATE FROST RISK
          </button>
        </form>

        <div className="lg:col-span-7 space-y-4">
          <div className="bg-white rounded-2xl border border-[#E4EAE2] p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs font-semibold text-slate-500 uppercase">
                  Simulated Frost Risk
                </div>
                <div className="text-3xl font-black text-[#143322] mt-1">
                  {result.riskScore} <span className="text-sm font-medium text-slate-400">/ 100</span>
                </div>
              </div>
              <span className={`px-3 py-1 rounded-full text-xs font-bold border ${riskBadgeStyle(result.category)}`}>
                {result.category}
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
              <div className="bg-[#F6F8F5] rounded-xl p-3">
                <div className="text-slate-500">Adjusted Plot Min</div>
                <div className="font-bold text-[#143322] text-sm">{result.adjustedMin}°C</div>
              </div>
              <div className="bg-[#F6F8F5] rounded-xl p-3">
                <div className="text-slate-500">Crop Threshold</div>
                <div className="font-bold text-[#143322] text-sm">{result.threshold}°C</div>
              </div>
              {baselineScore !== null && (
                <div className="bg-[#F6F8F5] rounded-xl p-3">
                  <div className="text-slate-500">Vs. Baseline ({baseline.plot_id})</div>
                  <div className="font-bold text-[#143322] text-sm">
                    {result.riskScore - baselineScore >= 0
                      ? `+${result.riskScore - baselineScore}`
                      : result.riskScore - baselineScore}{" "}
                    pts
                  </div>
                </div>
              )}
            </div>

            <div className="space-y-2 pt-2 border-t border-slate-100">
              <div className="text-xs font-bold text-[#143322] uppercase">Contributing Factors</div>
              {result.factors.map((f, i) => (
                <div key={i} className="text-xs flex justify-between gap-2 bg-[#FBFBF9] p-2.5 rounded-xl border border-[#EDF2EB]">
                  <div>
                    <b>{f.factor}:</b> {f.value}
                    <div className="text-slate-500">{f.detail}</div>
                  </div>
                </div>
              ))}
            </div>

            <div className="bg-[#143322] text-white rounded-xl p-4 text-xs space-y-1">
              <div className="text-lime-300 font-bold uppercase">Recommended Action</div>
              <p className="text-sm">{result.action}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
