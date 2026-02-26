"""
Pydantic schemas for the Course-to-Video Engine.

Defines strict data contracts between agents:
- CourseInput: user-provided topic + outline
- Segment / CourseScript: Brain Agent output
- AudioSegmentMeta / TimelineData: Performer Agent output
- JobStatus: API response model
"""

from __future__ import annotations

import enum
from typing import Optional

from pydantic import BaseModel, Field


# ── Segment types ────────────────────────────────────────────────
class SegmentType(str, enum.Enum):
    SLIDE = "slide"
    CODE = "code"
    DIAGRAM = "diagram"


class VisualStyle(str, enum.Enum):
    BULLET_POINTS = "bullet_points"
    TITLE_ONLY = "title_only"
    QUOTE = "quote"


# ── Input ────────────────────────────────────────────────────────
class CourseInput(BaseModel):
    """What the user sends to POST /generate."""
    topic: str = Field(..., min_length=1, description="Main topic of the course")
    learning_objectives: list[str] = Field(
        default_factory=list,
        description="What the learner should understand after watching",
    )
    subtopics: list[str] = Field(
        default_factory=list,
        description="Sub-sections to cover",
    )


# ── Brain Agent output ───────────────────────────────────────────
class Segment(BaseModel):
    """A single visual + narration segment."""
    id: str = Field(..., description="Unique segment id, e.g. seg1")
    type: SegmentType
    script: str = Field(..., min_length=1, description="Narration text for TTS")

    # slide-specific
    visual: Optional[VisualStyle] = None
    bullet_points: Optional[list[str]] = None
    title: Optional[str] = None

    # code-specific
    code: Optional[str] = None
    language: Optional[str] = Field(default="python", description="Programming language for syntax highlighting")

    # diagram-specific
    diagram: Optional[str] = None  # Mermaid syntax


class CourseScript(BaseModel):
    """Full structured script produced by the Brain Agent."""
    title: str
    segments: list[Segment] = Field(..., min_length=1)


# ── Performer Agent output ───────────────────────────────────────
class AudioSegmentMeta(BaseModel):
    """Timing metadata for one audio clip."""
    segment_id: str
    duration: float = Field(..., gt=0, description="Duration in seconds")
    audio_path: str


class TimelineData(BaseModel):
    """All audio timing metadata — sent to Remotion."""
    segments: list[AudioSegmentMeta]
    fps: int = 30

    @property
    def total_duration(self) -> float:
        return sum(s.duration for s in self.segments)

    @property
    def total_frames(self) -> int:
        return int(self.total_duration * self.fps)


# ── Job tracking ─────────────────────────────────────────────────
class JobStatusEnum(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobStatus(BaseModel):
    job_id: str
    status: JobStatusEnum = JobStatusEnum.PENDING
    video_path: Optional[str] = None
    error: Optional[str] = None
