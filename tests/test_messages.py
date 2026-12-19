"""Unit tests for src/core/messages.py."""

from __future__ import annotations

from src.core.messages import build_combined_message


SAMPLE_RULE = {
    "crop": "tomato",
    "stage": "seedling",
    "frost_actions": {
        "high": "Cover tomato seedlings with polythene sheets or dry straw before sunset.",
        "medium": "Keep covers ready at dusk.",
    },
    "rain_actions": {
        "light": "Delay foliar spraying.",
        "heavy": "Clear field drainage channels immediately and delay pesticide spraying.",
        "extreme": "Move people, livestock and tools to high ground; avoid steep slopes and report damage to your officer.",
    },
}


def test_frost_first_then_rain_and_word_limit():
    msg = build_combined_message(
        plot_name="Valley Bottom",
        crop="tomato",
        frost={"tier": "High", "adjusted_min_c": 2.0, "threshold_c": 4.0},
        rain={
            "tier": "heavy",
            "total_24h_mm": 72.0,
            "timing": "tomorrow afternoon",
        },
        flags=["waterlogging"],
        confidence={"lead_time_hours": 12, "overall": "Medium"},
        rule=SAMPLE_RULE,
    )
    assert msg.index("FROST HIGH") < msg.index("RAIN HEAVY")
    assert "tomorrow afternoon" in msg
    assert len(msg.split()) <= 60
