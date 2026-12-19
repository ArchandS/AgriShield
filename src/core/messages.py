"""Combined farmer alert message builder (<= ~60 words in English).

No AWS imports allowed in src/core/.
"""

from __future__ import annotations

from typing import Any, Dict, List


def _trim_words(text: str, max_words: int = 60) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[: max_words - 1]).rstrip(",.;:") + "."


def build_combined_message(
    *,
    plot_name: str,
    crop: str,
    frost: Dict[str, Any],
    rain: Dict[str, Any],
    flags: List[str],
    confidence: Dict[str, Any],
    rule: Dict[str, Any],
) -> str:
    """Build one short combined English message: frost first, then rain with timing.

    Extreme rain switches to safety-first messaging and never promises crop protection.
    Only uses actions from the provided crop rule dict.
    """
    rain_tier = rain["tier"]
    frost_tier = frost["tier"]
    lead_h = int(round(float(confidence.get("lead_time_hours", 12))))
    conf_label = confidence.get("overall", "Low")

    if rain_tier == "extreme":
        safety_action = (
            rule.get("rain_actions", {}).get("extreme")
            or "Move people, livestock and tools to high ground; avoid steep slopes and alert your officer."
        )
        msg = (
            f"SAFETY ALERT ({plot_name}): Extreme rain ({rain['total_24h_mm']:.0f}mm, {rain['timing']}). "
            f"{safety_action} "
            f"Frost: {frost_tier} ({frost['adjusted_min_c']:.1f}C). "
            f"[{lead_h}h lead, {conf_label} conf]"
        )
        return _trim_words(msg, 60)

    parts: List[str] = []

    # 1. Frost block first
    frost_actions = rule.get("frost_actions", {})
    if frost_tier == "High":
        action = frost_actions.get("high", "Cover sensitive plants before sunset.")
        parts.append(f"FROST HIGH ({frost['adjusted_min_c']:.1f}C): {action}")
    elif frost_tier == "Medium":
        action = frost_actions.get("medium", "Keep covers ready and check low beds at dusk.")
        parts.append(f"FROST MED ({frost['adjusted_min_c']:.1f}C): {action}")
    else:
        parts.append(f"Frost Low ({frost['adjusted_min_c']:.1f}C).")

    # 2. Rain block second with timing
    rain_actions = rule.get("rain_actions", {})
    if rain_tier == "heavy":
        action = rain_actions.get("heavy", "Clear drains and delay spraying.")
        extra = ""
        if "erosion_landslide_caution" in flags:
            extra = " Steep slope: watch for erosion."
        elif "waterlogging" in flags:
            extra = " Low plot: watch waterlogging."
        parts.append(
            f"RAIN HEAVY ({rain['total_24h_mm']:.0f}mm, {rain['timing']}): {action}{extra}"
        )
    elif rain_tier == "light":
        action = rain_actions.get("light", "Delay foliar spraying.")
        parts.append(
            f"Rain light ({rain['total_24h_mm']:.0f}mm, {rain['timing']}): {action}"
        )
    else:
        parts.append("Rain: none expected.")

    parts.append(f"[{plot_name}, {crop}; {lead_h}h lead, {conf_label} conf]")
    return _trim_words(" ".join(parts), 60)
