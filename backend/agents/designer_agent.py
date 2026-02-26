"""
Designer Agent — Visual Asset Preparation

Prepares the data bundle that Remotion needs to render the video:
- Writes segment JSON + timeline JSON to video-engine/public/data/
- Copies audio files to video-engine/public/audio/
- Renders Mermaid diagrams to SVG and copies to video-engine/public/diagrams/
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import sys
from pathlib import Path

from backend.schemas.models import CourseScript, TimelineData

logger = logging.getLogger(__name__)

# On Windows, npx is a .cmd script that needs shell=True
_SHELL = sys.platform == "win32"

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
VIDEO_ENGINE = PROJECT_ROOT / "video-engine"
PUBLIC_DIR = VIDEO_ENGINE / "public"
STORAGE_DIAGRAMS = PROJECT_ROOT / "storage" / "diagrams"
STORAGE_AUDIO = PROJECT_ROOT / "storage" / "audio"


def _render_mermaid_diagrams(script: CourseScript, job_id: str) -> dict[str, str]:
    """
    Render any diagram segments to SVG using mermaid-cli (mmdc).
    Returns a mapping of segment_id → SVG file path.
    """
    diagram_dir = STORAGE_DIAGRAMS / job_id
    diagram_dir.mkdir(parents=True, exist_ok=True)

    svg_map: dict[str, str] = {}

    for seg in script.segments:
        if seg.type.value != "diagram" or not seg.diagram:
            continue

        mmd_path = diagram_dir / f"{seg.id}.mmd"
        svg_path = diagram_dir / f"{seg.id}.svg"

        mmd_path.write_text(seg.diagram, encoding="utf-8")

        try:
            subprocess.run(
                ["npx", "-y", "@mermaid-js/mermaid-cli", "mmdc",
                 "-i", str(mmd_path), "-o", str(svg_path),
                 "-t", "dark", "--backgroundColor", "transparent"],
                capture_output=True,
                text=True,
                check=True,
                cwd=str(VIDEO_ENGINE),
                shell=_SHELL,
            )
            svg_map[seg.id] = str(svg_path)
            logger.info("Rendered diagram %s → %s", seg.id, svg_path)
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            logger.warning(
                "Mermaid CLI render failed for %s — diagram will be rendered "
                "directly in Remotion: %s",
                seg.id, exc,
            )
            # Keep the diagram segment as-is; DiagramScene renders it in React

    return svg_map


def _copy_audio_to_public(job_id: str, timeline: TimelineData) -> None:
    """Copy audio files to video-engine/public/audio/ so Remotion can access them."""
    public_audio = PUBLIC_DIR / "audio"
    public_audio.mkdir(parents=True, exist_ok=True)

    for seg_meta in timeline.segments:
        src = Path(seg_meta.audio_path)
        if src.exists():
            dst = public_audio / f"{seg_meta.segment_id}.mp3"
            shutil.copy2(str(src), str(dst))
            logger.info("Copied audio %s → %s", src.name, dst)


def _copy_diagrams_to_public(svg_map: dict[str, str]) -> None:
    """Copy rendered SVG diagrams to video-engine/public/diagrams/."""
    public_diagrams = PUBLIC_DIR / "diagrams"
    public_diagrams.mkdir(parents=True, exist_ok=True)

    for seg_id, svg_path in svg_map.items():
        src = Path(svg_path)
        if src.exists():
            dst = public_diagrams / f"{seg_id}.svg"
            shutil.copy2(str(src), str(dst))
            logger.info("Copied diagram %s → %s", src.name, dst)


def run_designer_agent(
    script: CourseScript,
    timeline: TimelineData,
    job_id: str,
) -> dict:
    """
    Prepare all visual assets and data files for Remotion rendering.

    1. Render Mermaid diagrams to SVG
    2. Copy audio files to Remotion public/
    3. Copy diagram SVGs to Remotion public/
    4. Write the combined data JSON for Remotion to consume

    Returns a dict with paths to the generated data files.
    """
    public_data = PUBLIC_DIR / "data"
    public_data.mkdir(parents=True, exist_ok=True)

    # ── Render diagrams ──────────────────────────────────────────
    svg_map = _render_mermaid_diagrams(script, job_id)

    # ── Copy assets to Remotion public/ ──────────────────────────
    _copy_audio_to_public(job_id, timeline)
    _copy_diagrams_to_public(svg_map)

    # ── Build Remotion input data ────────────────────────────────
    segments_data = []
    for seg in script.segments:
        seg_dict = seg.model_dump()
        if seg.id in svg_map:
            seg_dict["svg_path"] = svg_map[seg.id]
        segments_data.append(seg_dict)

    remotion_input = {
        "title": script.title,
        "segments": segments_data,
        "timeline": timeline.model_dump(),
        "job_id": job_id,
    }

    # Write input data for Remotion
    data_path = public_data / f"{job_id}.json"
    data_path.write_text(json.dumps(remotion_input, indent=2), encoding="utf-8")
    logger.info("Designer Agent wrote Remotion data → %s", data_path)

    return {
        "data_path": str(data_path),
        "svg_map": svg_map,
    }
