"""Voice synthesis adapter (Amazon Polly with Tamil availability check + WAV fallback)."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
import struct
from typing import Tuple
import wave

from src.adapters import RuntimeSettings, get_boto3_session


def _write_offline_alert_wav(path: Path, is_high_risk: bool = True) -> None:
    """Generate a short, valid 16-bit PCM WAV alert chime for offline phone simulator."""
    sample_rate = 16000
    duration_s = 1.2
    n_samples = int(sample_rate * duration_s)
    freqs = (523.25, 659.25, 783.99) if is_high_risk else (440.0, 523.25, 440.0)
    seg = n_samples // len(freqs)

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            freq = freqs[min(i // seg, len(freqs) - 1)]
            env = math.sin(math.pi * (i % seg) / seg)
            val = int(12000 * env * math.sin(2.0 * math.pi * freq * i / sample_rate))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))


class PollyVoiceAdapter:
    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings
        self.audio_dir = Path(settings.local_data_dir) / "audio"
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    def synthesize(
        self,
        *,
        alert_id: str,
        tamil_text: str,
        english_text: str,
        is_high_risk: bool = True,
    ) -> Tuple[str, str]:
        """Return (audio_path_or_s3_uri, voice_note).

        Polly Tamil (ta-IN) support is checked dynamically; if unavailable or in
        local/DRY_RUN mode, generates/uses a cached fallback audio file and labels it clearly.
        """
        text_hash = hashlib.sha256(tamil_text.encode("utf-8")).hexdigest()[:12]
        local_wav = self.audio_dir / f"alert_{text_hash}.wav"
        local_mp3 = self.audio_dir / f"alert_{text_hash}.mp3"

        if local_mp3.exists():
            return str(local_mp3), "Cached Polly audio"
        if local_wav.exists():
            return str(local_wav), "Cached offline simulated audio chime (fallback)"

        if self.settings.mode == "aws" and not self.settings.dry_run:
            session = get_boto3_session(self.settings)
            s3 = session.client("s3", region_name=self.settings.aws_region)
            s3_key = f"audio/alert_{text_hash}.mp3"
            try:
                s3.head_object(Bucket=self.settings.s3_bucket, Key=s3_key)
                return f"s3://{self.settings.s3_bucket}/{s3_key}", "Cached Polly S3 audio"
            except Exception:
                pass

            try:
                polly = session.client("polly", region_name=self.settings.aws_region)
                voices = polly.describe_voices(LanguageCode="ta-IN").get("Voices", [])
                if voices:
                    voice_id = voices[0]["Id"]
                    synth = polly.synthesize_speech(
                        Text=tamil_text, OutputFormat="mp3", VoiceId=voice_id
                    )
                    note = f"Polly Tamil voice ({voice_id})"
                else:
                    # Fallback to Indian English voice when ta-IN is unavailable
                    synth = polly.synthesize_speech(
                        Text=english_text,
                        OutputFormat="mp3",
                        VoiceId="Kajal",
                        Engine="neural",
                    )
                    note = "FALLBACK VOICE (en-IN Kajal): Polly ta-IN unavailable; Tamil text sent via SMS"

                audio_bytes = synth["AudioStream"].read()
                local_mp3.write_bytes(audio_bytes)
                try:
                    s3.put_object(
                        Bucket=self.settings.s3_bucket,
                        Key=s3_key,
                        Body=audio_bytes,
                        ContentType="audio/mpeg",
                    )
                except Exception:
                    pass
                return str(local_mp3), note
            except Exception as exc:
                print(
                    f"[PollyVoiceAdapter] Polly unavailable in '{self.settings.aws_region}' "
                    f"({exc}); using offline fallback audio."
                )

        _write_offline_alert_wav(local_wav, is_high_risk=is_high_risk)
        return (
            str(local_wav),
            "FALLBACK SIMULATED AUDIO: Offline alert chime + Tamil text (Polly not called)",
        )
