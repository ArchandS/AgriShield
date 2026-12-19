"""Central configuration constants for AgriShield risk engine and calibration.

No AWS imports are allowed in src/core/.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class FrostConfig:
    """Parameters for plot-level frost risk adjustment and tiering."""

    # Standard environmental lapse rate: 6.5 C per 1000 m elevation gain
    lapse_rate_c_per_1000m: float = 6.5
    # Maximum radiative cooling offset in sheltered low-lying cold pockets
    cold_pocket_offset_c: float = -3.0
    # Cold-pocket cooling only applies fully on clear & calm nights
    clear_cloud_max_pct: float = 35.0
    partial_cloud_max_pct: float = 70.0
    calm_wind_max_kmh: float = 8.0
    breezy_wind_max_kmh: float = 16.0
    # If hourly precipitation exceeds this (mm), radiative cold-pocket cooling is suppressed
    rain_suppress_mm: float = 0.2
    # Margin above crop frost threshold for Medium / High risk tiers:
    # - adjusted_min <= threshold -> HIGH
    # - threshold < adjusted_min <= threshold + medium_margin_c -> MEDIUM
    # - adjusted_min > threshold + medium_margin_c -> LOW
    medium_margin_c: float = 2.0
    # Night window (hours inclusive, local time 18:00..23:00 and 00:00..08:00)
    night_start_hour: int = 18
    night_end_hour: int = 8


@dataclass(frozen=True)
class RainConfig:
    """Parameters for plot-level rainfall risk tiering.

    NOTE: Rain category thresholds below are placeholder demo limits and MUST be
    verified against current India Meteorological Department (IMD) definitions
    (Light: 2.5-15.5 mm, Moderate: 15.6-64.4 mm, Heavy: 64.5-115.5 mm,
    Very Heavy: 115.6-204.4 mm, Extremely Heavy: >=204.5 mm in 24h) before
    any operational deployment.
    """

    # 24h total precipitation thresholds (mm) - check against IMD definitions!
    light_min_mm: float = 2.5
    heavy_min_mm: float = 64.5
    extreme_min_mm: float = 115.6
    # Peak hourly intensity (mm/h) that can also escalate to heavy/extreme
    heavy_hourly_mm: float = 15.0
    extreme_hourly_mm: float = 30.0
    # Minimum probability (%) to treat forecast rain as actionable
    min_actionable_prob_pct: float = 30.0
    # Steep slope threshold (degrees) for erosion/landslide caution
    steep_slope_deg: float = 15.0


@dataclass(frozen=True)
class CalibrationConfig:
    """Parameters for village-level feedback calibration."""

    # Minimum number of reports before any calibration offset is applied
    min_reports_for_calibration: int = 3
    # Step size (C) per miss/false-alarm adjustment
    cold_nudge_c: float = -0.5
    warm_nudge_c: float = 0.3
    # Hard safety caps on total village offset (C)
    min_offset_c: float = -3.0
    max_offset_c: float = 2.0


FROST_CONFIG = FrostConfig()
RAIN_CONFIG = RainConfig()
CALIBRATION_CONFIG = CalibrationConfig()

# Demo Nilgiris & Western Ghats villages with approximate coordinates & elevations (m)
DEMO_VILLAGES: Dict[str, Tuple[float, float, float]] = {
    "Ooty": (11.4102, 76.6950, 2240.0),
    "Coonoor": (11.3530, 76.7959, 1850.0),
    "Kotagiri": (11.4216, 76.8617, 1793.0),
    "Kodaikanal": (10.2381, 77.4892, 2133.0),
    "Valparai": (10.3270, 76.9554, 1193.0),
}
