"""
Editor Agent — Final Video Assembly

Renders the Remotion composition to a video file and merges
with concatenated audio to produce the final MP4.

Uses pure Python for MP3 concatenation and FFmpeg only for
the final audio+video merge (via Remotion's built-in audio support
or a subprocess call if FFmpeg is available).
"""

from __future__ import annotations

import json
import logging
import subprocess
import shutil
import sys
from pathlib import Path

# On Windows, npx/ffmpeg are .cmd scripts that need shell=True
_SHELL = sys.platform == "win32"

from backend.schemas.models import TimelineData

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
VIDEO_ENGINE = PROJECT_ROOT / "video-engine"
STORAGE_FINAL = PROJECT_ROOT / "storage" / "final"
STORAGE_AUDIO = PROJECT_ROOT / "storage" / "audio"
PUBLIC_DATA = VIDEO_ENGINE / "public" / "data"


def _concat_audio_python(timeline: TimelineData, job_id: str) -> Path:
    """
    Concatenate MP3 files using pure Python binary append.
    MP3 is a streaming format — files can be concatenated directly.
    """
    audio_dir = STORAGE_AUDIO / job_id
    merged_path = audio_dir / "merged.mp3"

    with open(merged_path, "wb") as outfile:
        for seg_meta in timeline.segments:
            src = Path(seg_meta.audio_path)
            if src.exists():
                with open(src, "rb") as infile:
                    shutil.copyfileobj(infile, outfile)
                logger.info("Appended audio: %s", src.name)
            else:
                logger.warning("Audio file missing: %s", src)

    logger.info("Merged audio → %s", merged_path)
    return merged_path


def _check_ffmpeg_available() -> bool:
    """Check if FFmpeg is on PATH."""
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True, text=True, check=True,
            shell=_SHELL,
        )
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False


def _render_remotion(job_id: str, total_frames: int) -> Path:
    """
    Render the Remotion composition to MP4 using the Remotion CLI.
    Passes the job data as props via a file (avoids shell escaping issues on Windows).
    """
    STORAGE_FINAL.mkdir(parents=True, exist_ok=True)
    output_path = STORAGE_FINAL / f"{job_id}_video.mp4"

    # Read the data file and write props to a temp file
    # (avoids Windows cmd.exe interpreting { } in JSON)
    data_path = PUBLIC_DATA / f"{job_id}.json"
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    props_file = PUBLIC_DATA / f"{job_id}_props.json"
    props_file.write_text(json.dumps({"data": data}), encoding="utf-8")

    cmd = [
        "npx", "remotion", "render",
        "src/index.ts",
        "CourseVideo",
        str(output_path),
        "--props", str(props_file),
    ]
    logger.info("Rendering Remotion video (%d frames)...", total_frames)

    result = subprocess.run(
        cmd,
        cwd=str(VIDEO_ENGINE),
        capture_output=True,
        text=True,
        shell=_SHELL,
    )

    if result.returncode != 0:
        logger.error("Remotion render stderr: %s", result.stderr[-1000:])
        logger.error("Remotion render stdout: %s", result.stdout[-1000:])
        raise RuntimeError(f"Remotion render failed: {result.stderr[-500:]}")

    logger.info("Remotion render → %s", output_path)
    return output_path


def _merge_audio_video_ffmpeg(video_path: Path, audio_path: Path, output_path: Path) -> None:
    """Merge video + audio using FFmpeg."""
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        check=True,
        shell=_SHELL,
    )
    logger.info("FFmpeg merged → %s", output_path)


def run_editor_agent(timeline: TimelineData, job_id: str) -> str:
    """
    Assemble the final video:
    1. Concatenate segment audio files (pure Python)
    2. Render Remotion composition to MP4
    3. If FFmpeg available, merge audio+video; otherwise outputs are separate

    Returns the path to the final output file.
    """
    STORAGE_FINAL.mkdir(parents=True, exist_ok=True)

    # Step 1: Merge all segment audio into one MP3
    merged_audio = _concat_audio_python(timeline, job_id)

    # Step 2: Render Remotion composition
    total_frames = timeline.total_frames
    logger.info("Total video duration: %.1fs (%d frames)", timeline.total_duration, total_frames)
    rendered_video = _render_remotion(job_id, total_frames)

    # Step 3: Merge audio + video
    final_path = STORAGE_FINAL / f"{job_id}.mp4"

    if _check_ffmpeg_available():
        _merge_audio_video_ffmpeg(rendered_video, merged_audio, final_path)
        # Cleanup intermediate video
        try:
            rendered_video.unlink()
        except OSError:
            pass
    else:
        # FFmpeg not available — just rename the video file as final output
        # and save audio separately (user can merge manually or install FFmpeg)
        logger.warning(
            "FFmpeg not found — saving video and audio separately. "
            "Install FFmpeg to get a single merged MP4."
        )
        final_path = rendered_video
        logger.info("Audio at: %s", merged_audio)
        logger.info("Video at: %s", rendered_video)

    logger.info("Editor Agent complete → %s", final_path)
    return str(final_path)
