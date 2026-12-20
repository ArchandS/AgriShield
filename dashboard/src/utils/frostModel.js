// Client-side deterministic frost model & crop rules mirror for What-If Simulator and Demo Mode.
// Clearly labelled as simulated inputs when used in What-If Simulator or Demo Mode.

export const CROP_THRESHOLDS = {
  tomato: { seedling: 4.0, flowering: 3.0, vegetative: 3.5, harvest: 2.5 },
  potato: { seedling: 2.5, vegetative: 2.0, flowering: 2.0, harvest: 1.0 },
  carrot: { seedling: 3.0, vegetative: 2.0, flowering: 2.5, harvest: 1.5 },
  tea: { seedling: 2.0, vegetative: 1.5, flowering: 1.5, harvest: 1.5 },
  cabbage: { seedling: 2.0, vegetative: 1.0, flowering: 1.5, harvest: 1.0 },
  beans: { seedling: 3.5, vegetative: 3.0, flowering: 3.5, harvest: 2.5 },
};

export const CROP_ACTIONS = {
  tomato: {
    CRITICAL: "Cover seedlings with polythene sheets or dry straw before sunset; alert your local horticulture officer.",
    HIGH: "Cover tomato rows with polythene/straw before dusk and avoid evening overhead watering.",
    MODERATE: "Monitor night temperature closely and keep frost covers ready at dusk.",
    LOW: "No frost protection needed; continue standard crop monitoring.",
  },
  potato: {
    CRITICAL: "Earth up soil around stems, apply dry mulch, and cover exposed tubers before midnight.",
    HIGH: "Apply dry straw mulch over ridges before nightfall.",
    MODERATE: "Inspect low-lying potato ridges at dusk and prepare mulch.",
    LOW: "Normal field operations; monitor forecast updates.",
  },
  carrot: {
    CRITICAL: "Cover raised carrot beds with dry bracken or shade cloth before sunset.",
    HIGH: "Cover young carrot beds with dry mulch before nightfall.",
    MODERATE: "Inspect valley-bottom beds at dusk.",
    LOW: "No frost action required.",
  },
  tea: {
    CRITICAL: "Retain shade-tree canopy in frost hollows, skip evening pruning, and contact UPASI/extension officer.",
    HIGH: "Leave shade canopy intact in frost pockets and delay early-morning plucking.",
    MODERATE: "Avoid plucking in frost-prone hollows until morning sun warms leaves.",
    LOW: "Normal estate schedule.",
  },
  cabbage: {
    CRITICAL: "Apply light furrow irrigation before dusk and cover young heads with dry leaves.",
    HIGH: "Keep furrow moisture adequate before sunset and cover tender heads.",
    MODERATE: "Monitor low-lying plots after midnight.",
    LOW: "No frost action required.",
  },
  beans: {
    CRITICAL: "Cover bush bean rows with straw or polythene before dusk; avoid evening irrigation.",
    HIGH: "Cover bean rows before sunset and avoid late-evening watering.",
    MODERATE: "Keep row covers handy in sheltered hollows.",
    LOW: "Normal field schedule.",
  },
};

export function calculateWhatIfFrost({
  crop = "tomato",
  stage = "seedling",
  elevationM = 2240,
  gridElevationM = 2160,
  minTempC = 7.0,
  humidityPct = 88,
  windKmh = 3.0,
  coldPocket = true,
}) {
  const threshold = CROP_THRESHOLDS[crop]?.[stage] ?? 3.0;
  const elevCorr = -((elevationM - gridElevationM) / 1000) * 6.5;
  const coldCorr = coldPocket && windKmh <= 8 ? -3.0 : coldPocket && windKmh <= 16 ? -1.5 : 0.0;
  const adjustedMin = Number((minTempC + elevCorr + coldCorr).toFixed(2));

  let score = 45 + (threshold - adjustedMin) * 14;
  if (humidityPct >= 85) score += 8;
  if (windKmh <= 8) score += 7;
  if (coldPocket && coldCorr < 0) score += 10;
  const riskScore = Math.max(5, Math.min(98, Math.round(score)));

  let category = "LOW";
  if (riskScore >= 80 || adjustedMin <= threshold - 1.5) category = "CRITICAL";
  else if (riskScore >= 60 || adjustedMin <= threshold) category = "HIGH";
  else if (riskScore >= 35 || adjustedMin <= threshold + 2.0) category = "MODERATE";

  const factors = [
    {
      factor: "Minimum temperature",
      value: `${minTempC.toFixed(1)}°C (adjusted ${adjustedMin.toFixed(1)}°C)`,
      impact: adjustedMin <= threshold + 2 ? "increases" : "neutral",
      detail: `Elevation adjustment ${elevCorr >= 0 ? "+" : ""}${elevCorr.toFixed(2)}°C; cold-pocket ${coldCorr.toFixed(1)}°C.`,
    },
    {
      factor: "Relative humidity",
      value: `${humidityPct}%`,
      impact: humidityPct >= 80 ? "increases" : "neutral",
      detail: humidityPct >= 80 ? "High moisture near dew point increases frost deposition." : "Moderate moisture.",
    },
    {
      factor: "Wind speed",
      value: `${windKmh} km/h`,
      impact: windKmh <= 8 ? "increases" : "decreases",
      detail: windKmh <= 8 ? "Calm air allows cold air pooling in low pockets." : "Wind mixes air and reduces radiative cooling.",
    },
    {
      factor: "Crop & stage",
      value: `${crop} (${stage})`,
      impact: adjustedMin <= threshold ? "increases" : "neutral",
      detail: `Placeholder threshold: ${threshold.toFixed(1)}°C.`,
    },
  ];

  return {
    adjustedMin,
    threshold,
    riskScore,
    category,
    factors,
    action: CROP_ACTIONS[crop]?.[category] || "Monitor night temperature and prepare crop covers.",
  };
}

export function riskBadgeStyle(categoryOrTier) {
  const v = String(categoryOrTier || "LOW").toUpperCase();
  if (v === "CRITICAL") return "bg-rose-950 text-rose-100 border-rose-800";
  if (v === "HIGH") return "bg-red-100 text-red-900 border-red-300";
  if (v === "MODERATE" || v === "MEDIUM") return "bg-amber-100 text-amber-900 border-amber-300";
  return "bg-emerald-100 text-emerald-900 border-emerald-300";
}

export function getPlotFrostCategory(plot) {
  const f = plot?.latest_alert?.payload?.frost;
  if (f?.risk_category) return f.risk_category;
  const tier = plot?.latest_alert?.frost_tier || "Low";
  if (tier === "High") return "HIGH";
  if (tier === "Medium") return "MODERATE";
  return "LOW";
}

export function getPlotFrostScore(plot) {
  const f = plot?.latest_alert?.payload?.frost;
  if (typeof f?.risk_score === "number") return f.risk_score;
  const tier = plot?.latest_alert?.frost_tier || "Low";
  if (tier === "High") return 76;
  if (tier === "Medium") return 48;
  return 18;
}

export const DEMO_SAMPLE_PLOTS = [
  {
    plot_id: "DEMO-P001",
    farmer_id: "DEMO-F001",
    plot_name: "Ooty Valley Cold Pocket (DEMO)",
    village: "Ooty",
    lat: 11.4085,
    lon: 76.6932,
    crop: "tomato",
    stage: "seedling",
    elevation_m: 2470,
    grid_elevation_m: 2160,
    cold_pocket: true,
    low_lying: true,
    slope_deg: 4,
    is_simulated: true,
    latest_alert: {
      alert_id: "DEMO-ALT-01",
      plot_id: "DEMO-P001",
      village: "Ooty",
      frost_tier: "High",
      rain_tier: "heavy",
      confidence_overall: "Medium",
      delivery_status: "DEMO_DATA",
      delivery_channel: "simulator",
      message_en: "FROST HIGH (2.0C): Cover tomato seedlings before sunset. RAIN HEAVY (66mm, tomorrow afternoon): Clear drains. [DEMO DATA]",
      message_ta: "உறைபனி எச்சரிக்கை (அதிகம்) (2.0C): சூரிய அஸ்தமனத்திற்கு முன் தக்காளி நாற்றுகளை மூடுங்கள். [DEMO DATA]",
      generated_at: new Date().toISOString(),
      payload: {
        confidence: { overall: "Medium", data_source: "DEMO SAMPLE (offline)", forecast_timestamp: new Date().toISOString(), lead_time_hours: 10 },
        frost: {
          tier: "High",
          risk_category: "CRITICAL",
          risk_score: 86,
          adjusted_min_c: 1.98,
          threshold_c: 4.0,
          humidity_pct: 91,
          wind_speed_kmh: 2.5,
          cloud_cover_pct: 10,
          contributing_factors: [
            { factor: "Forecast minimum temperature", value: "7.0°C (adjusted 2.0°C)", impact: "increases", detail: "Elevation offset -2.02°C from 2470m vs 2160m grid." },
            { factor: "Relative humidity", value: "91%", impact: "increases", detail: "High moisture increases frost deposition." },
            { factor: "Wind & cloud cover", value: "2.5 km/h, 10% cloud", impact: "increases", detail: "Clear & calm: full cold-pocket -3.0°C." },
            { factor: "Crop & stage", value: "tomato (seedling)", impact: "increases", detail: "Placeholder threshold: 4.0°C." },
          ],
        },
        rain: { tier: "heavy", total_24h_mm: 66, timing: "tomorrow afternoon" },
        reasoning: { frost: { forecast_min_c: 7.0, elevation_correction_c: -2.02, cold_pocket_correction_c: -3.0, dew_point_c: 5.5 } },
      },
    },
  },
  {
    plot_id: "DEMO-P002",
    farmer_id: "DEMO-F001",
    plot_name: "Ooty Upper Ridge (DEMO)",
    village: "Ooty",
    lat: 11.414,
    lon: 76.698,
    crop: "tomato",
    stage: "seedling",
    elevation_m: 2080,
    grid_elevation_m: 2160,
    cold_pocket: false,
    low_lying: false,
    slope_deg: 10,
    is_simulated: true,
    latest_alert: {
      alert_id: "DEMO-ALT-02",
      plot_id: "DEMO-P002",
      village: "Ooty",
      frost_tier: "Low",
      rain_tier: "heavy",
      confidence_overall: "Medium",
      delivery_status: "DEMO_DATA",
      delivery_channel: "simulator",
      message_en: "Frost Low (7.5C). RAIN HEAVY (66mm, tomorrow afternoon): Clear drains. [DEMO DATA]",
      message_ta: "உறைபனி குறைவு (7.5C). கனமழை எச்சரிக்கை (66mm, நாளை மதியம்). [DEMO DATA]",
      generated_at: new Date().toISOString(),
      payload: {
        confidence: { overall: "Medium", data_source: "DEMO SAMPLE (offline)", forecast_timestamp: new Date().toISOString(), lead_time_hours: 10 },
        frost: {
          tier: "Low",
          risk_category: "LOW",
          risk_score: 14,
          adjusted_min_c: 7.52,
          threshold_c: 4.0,
          humidity_pct: 74,
          wind_speed_kmh: 9.0,
          cloud_cover_pct: 35,
          contributing_factors: [
            { factor: "Forecast minimum temperature", value: "7.0°C (adjusted 7.5°C)", impact: "neutral", detail: "Lower elevation ridge +0.52°C warmer than grid." },
            { factor: "Cold-air drainage", value: "Upper slope", impact: "decreases", detail: "No cold-air pooling on upper ridge." },
          ],
        },
        rain: { tier: "heavy", total_24h_mm: 66, timing: "tomorrow afternoon" },
        reasoning: { frost: { forecast_min_c: 7.0, elevation_correction_c: 0.52, cold_pocket_correction_c: 0.0, dew_point_c: 4.5 } },
      },
    },
  },
];
