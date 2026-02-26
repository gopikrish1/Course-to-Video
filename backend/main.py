"""
FastAPI Application — Course-to-Video Engine API

Endpoints:
  POST /generate  — Start a video generation job
  GET  /status/{job_id} — Check job status
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.schemas.models import CourseInput, JobStatus, JobStatusEnum
from backend.workflow import app_workflow

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-7s | %(message)s",
)
logger = logging.getLogger(__name__)

# ── In-memory job store (MVP) ────────────────────────────────────
jobs: dict[str, JobStatus] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Course-to-Video Engine starting up")
    yield
    logger.info("👋 Shutting down")


app = FastAPI(
    title="Course-to-Video Engine",
    description="Transform structured course outlines into narrated MP4 videos",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Background job runner ────────────────────────────────────────

async def _run_pipeline(job_id: str, course_input: CourseInput) -> None:
    """Run the LangGraph workflow in a background thread."""
    jobs[job_id].status = JobStatusEnum.PROCESSING
    logger.info("Pipeline started for job %s", job_id)

    try:
        # Run the synchronous LangGraph workflow in a thread
        result = await asyncio.to_thread(
            app_workflow.invoke,
            {
                "course_input": course_input.model_dump(),
                "job_id": job_id,
            },
        )

        if result.get("error"):
            jobs[job_id].status = JobStatusEnum.FAILED
            jobs[job_id].error = result["error"]
            logger.error("Pipeline failed for job %s: %s", job_id, result["error"])
        else:
            jobs[job_id].status = JobStatusEnum.COMPLETED
            jobs[job_id].video_path = result.get("video_path")
            logger.info("Pipeline completed for job %s: %s", job_id, result.get("video_path"))

    except Exception as exc:
        jobs[job_id].status = JobStatusEnum.FAILED
        jobs[job_id].error = str(exc)
        logger.exception("Pipeline crashed for job %s", job_id)


# ── API Endpoints ────────────────────────────────────────────────

@app.post("/generate", response_model=JobStatus)
async def generate_video(course_input: CourseInput) -> JobStatus:
    """
    Start a new video generation job.

    Returns the job_id immediately; processing happens in background.
    """
    job_id = str(uuid.uuid4())[:8]
    job = JobStatus(job_id=job_id, status=JobStatusEnum.PENDING)
    jobs[job_id] = job

    # Launch pipeline in background
    asyncio.create_task(_run_pipeline(job_id, course_input))

    logger.info("Job %s created for topic: %s", job_id, course_input.topic)
    return job


@app.get("/status/{job_id}", response_model=JobStatus)
async def get_status(job_id: str) -> JobStatus:
    """Check the status of a video generation job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return jobs[job_id]


@app.get("/health")
async def health():
    return {"status": "ok"}
