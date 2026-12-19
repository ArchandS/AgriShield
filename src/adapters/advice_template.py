"""Template-based advice and report-parsing adapter (MODE=local / DRY_RUN fallback)."""

from __future__ import annotations

from typing import Any, Dict


class TemplateAdviceAdapter:
    """Deterministic advice phrasing and keyword-based report parser."""

    def phrase_advice(
        self, assessment: Dict[str, Any], rule: Dict[str, Any]
    ) -> str:
        # The pure risk engine already constructs a concise, rule-constrained message.
        return str(assessment["message_en"])

    def parse_report_text(self, raw_text: str) -> Dict[str, str]:
        text = (raw_text or "").lower()
        if any(k in text for k in ("frost", "ice", "freeze", "frozen", "chill", "cold", "பனி")):
            event = "frost_hit"
        elif any(k in text for k in ("waterlog", "flood", "standing water", "drain", "mud", "நீர்")):
            event = "waterlogging"
        elif any(k in text for k in ("no damage", "safe", "fine", "ok", "good", "பாதிப்பு இல்லை")):
            event = "no_damage"
        else:
            event = "other"
        return {"event": event, "parser": "keyword-local"}
