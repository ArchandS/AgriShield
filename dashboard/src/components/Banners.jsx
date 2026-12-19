import React from "react";

export default function Banners({ banners, mode }) {
  if (!banners) return null;
  return (
    <div className="space-y-2 mb-4">
      <div className="flex flex-wrap gap-2">
        {banners.simulated_data && (
          <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-900 border border-amber-300">
            SIMULATED DATA: Demo farmers, phone numbers, and sample forecasts ({mode} mode)
          </span>
        )}
        {banners.unverified_agronomy && (
          <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-rose-100 text-rose-900 border border-rose-300">
            UNVERIFIED AGRONOMY DATA: Crop thresholds in crop_rules.json are placeholders
          </span>
        )}
        <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-sky-100 text-sky-900 border border-sky-300">
          Decision aid, not a guaranteed forecast
        </span>
      </div>
    </div>
  );
}
