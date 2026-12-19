"""Tamil translation adapter (Amazon Translate + local/S3 cache + offline fallback)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict

from src.adapters import RuntimeSettings, get_boto3_session

# Offline Tamil phrase fragments so local mode & cached demos work without AWS Translate
OFFLINE_GLOSSARY: Dict[str, str] = {
    "FROST HIGH": "உறைபனி எச்சரிக்கை (அதிகம்)",
    "FROST MED": "உறைபனி எச்சரிக்கை (நடுத்தரம்)",
    "Frost Low": "உறைபனி குறைவு",
    "RAIN HEAVY": "கனமழை எச்சரிக்கை",
    "Rain light": "லேசான மழை",
    "Rain: none expected.": "மழை எதிர்பார்க்கப்படவில்லை.",
    "SAFETY ALERT": "பாதுகாப்பு எச்சரிக்கை",
    "tomorrow afternoon": "நாளை மதியம்",
    "tomorrow morning": "நாளை காலை",
    "tonight/evening": "இன்று இரவு",
    "overnight": "நள்ளிரவில்",
    "Clear field drainage channels immediately and delay pesticide spraying.": "வயல் வடிகால் கால்வாய்களை உடனே சுத்தம் செய்து மருந்து தெளிப்பதை தள்ளிப் போடுங்கள்.",
    "Cover tomato seedlings with polythene sheets or dry straw before sunset; light smoke pots on upwind edge if calm.": "சூரிய அஸ்தமனத்திற்கு முன் தக்காளி நாற்றுகளை பாலிதீன் அல்லது வைக்கோலால் மூடுங்கள்.",
}


def offline_tamil_fallback(english_text: str) -> str:
    """Best-effort offline Tamil translation for demo/dry-run mode."""
    out = english_text
    for en, ta in OFFLINE_GLOSSARY.items():
        if en in out:
            out = out.replace(en, ta)
    if out == english_text:
        return f"[தமிழ் மாதிரி / Offline TA] {english_text}"
    return out


class TranslateAdapter:
    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings
        self.cache_dir = Path(settings.local_data_dir) / "translate_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_file = self.cache_dir / "ta_cache.json"
        self._mem: Dict[str, str] = self._load_local_cache()

    def _load_local_cache(self) -> Dict[str, str]:
        if self.cache_file.exists():
            return json.loads(self.cache_file.read_text(encoding="utf-8"))
        return {}

    def _save_local_cache(self) -> None:
        self.cache_file.write_text(
            json.dumps(self._mem, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def translate_to_tamil(self, english_text: str) -> str:
        key = hashlib.sha256(english_text.encode("utf-8")).hexdigest()[:16]
        if key in self._mem:
            return self._mem[key]

        if self.settings.mode == "aws" and not self.settings.dry_run:
            s3_key = f"translations/{key}.txt"
            session = get_boto3_session(self.settings)
            s3 = session.client("s3", region_name=self.settings.aws_region)
            try:
                obj = s3.get_object(Bucket=self.settings.s3_bucket, Key=s3_key)
                ta = obj["Body"].read().decode("utf-8")
                self._mem[key] = ta
                self._save_local_cache()
                return ta
            except Exception:
                pass

            try:
                tr = session.client("translate", region_name=self.settings.aws_region)
                resp = tr.translate_text(
                    Text=english_text,
                    SourceLanguageCode="en",
                    TargetLanguageCode="ta",
                )
                ta = str(resp["TranslatedText"])
                self._mem[key] = ta
                self._save_local_cache()
                try:
                    s3.put_object(
                        Bucket=self.settings.s3_bucket,
                        Key=s3_key,
                        Body=ta.encode("utf-8"),
                        ContentType="text/plain; charset=utf-8",
                    )
                except Exception:
                    pass
                return ta
            except Exception as exc:
                print(
                    f"[TranslateAdapter] Amazon Translate unavailable in "
                    f"'{self.settings.aws_region}' ({exc}); using offline Tamil fallback."
                )

        ta = offline_tamil_fallback(english_text)
        self._mem[key] = ta
        self._save_local_cache()
        return ta
