"""
Performer Agent — Audio & Timing Engine

Generates TTS audio for each segment via OpenAI Audio API,
extracts durations via mutagen, and produces TimelineData.
"""

from __future__ import annotations

import logging
from pathlib import Path

from mutagen.mp3 import MP3
from openai import OpenAI

from backend.schemas.models import (
    AudioSegmentMeta,
    CourseScript,
    TimelineData,
)

logger = logging.getLogger(__name__)

STORAGE_AUDIO = Path(__file__).resolve().parent.parent.parent / "storage" / "audio"


def _get_duration(audio_path: Path) -> float:
    """Use mutagen to extract the duration of an MP3 file in seconds."""
    audio = MP3(str(audio_path))
    return audio.info.length


def run_performer_agent(
    script: CourseScript,
    client: OpenAI,
    job_id: str,
    *,
    voice: str = "alloy",
    tts_model: str = "tts-1",
    max_retries: int = 2,
) -> TimelineData:
    """
    Generate TTS audio for every segment and return timing metadata.

    Audio files are saved to storage/audio/{job_id}/seg{n}.mp3.
    """
    job_audio_dir = STORAGE_AUDIO / job_id
    job_audio_dir.mkdir(parents=True, exist_ok=True)

    metas: list[AudioSegmentMeta] = []

    for seg in script.segments:
        audio_path = job_audio_dir / f"{seg.id}.mp3"

        # ── TTS generation with retry ────────────────────────────
        last_err: Exception | None = None
        for attempt in range(1, max_retries + 1):
            try:
                logger.info("TTS for %s (attempt %d)", seg.id, attempt)
                response = client.audio.speech.create(
                    model=tts_model,
                    voice=voice,
                    input=seg.script,
                )
                response.stream_to_file(str(audio_path))
                break
            except Exception as exc:
                last_err = exc
                logger.warning("TTS failed for %s (attempt %d): %s", seg.id, attempt, exc)
        else:
            raise RuntimeError(
                f"TTS failed for segment {seg.id} after {max_retries} attempts: {last_err}"
            )

        # ── Duration extraction ──────────────────────────────────
        duration = _get_duration(audio_path)
        logger.info("Segment %s: %.2fs  →  %s", seg.id, duration, audio_path)

        metas.append(
            AudioSegmentMeta(
                segment_id=seg.id,
                duration=duration,
                audio_path=str(audio_path),
            )
        )

    timeline = TimelineData(segments=metas)
    logger.info(
        "Performer Agent complete: %d segments, %.1fs total",
        len(metas),
        timeline.total_duration,
    )

    # Persist timeline JSON for Remotion
    timeline_path = job_audio_dir / "timeline.json"
    timeline_path.write_text(timeline.model_dump_json(indent=2), encoding="utf-8")

    return timeline
