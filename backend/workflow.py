"""
LangGraph Workflow — Orchestration State Machine

Wires the four agents into a sequential pipeline:
  Brain → Performer → Designer → Editor

with conditional retry on Brain Agent validation failure.
"""

from __future__ import annotations

import logging
import os
from typing import Any, TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, StateGraph
from openai import OpenAI

from backend.agents.brain_agent import run_brain_agent
from backend.agents.designer_agent import run_designer_agent
from backend.agents.editor_agent import run_editor_agent
from backend.agents.performer_agent import run_performer_agent
from backend.schemas.models import CourseInput, CourseScript, TimelineData

logger = logging.getLogger(__name__)

load_dotenv()


# ── Graph state ──────────────────────────────────────────────────
class GraphState(TypedDict, total=False):
    course_input: dict
    job_id: str
    script: dict | None
    timeline: dict | None
    designer_output: dict | None
    video_path: str | None
    error: str | None
    status: str


# ── Node functions ───────────────────────────────────────────────

def brain_node(state: GraphState) -> dict[str, Any]:
    """Run the Brain Agent to generate a course script."""
    try:
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        course_input = CourseInput.model_validate(state["course_input"])
        script = run_brain_agent(course_input, client)
        return {"script": script.model_dump(), "status": "brain_complete"}
    except Exception as exc:
        logger.error("Brain Agent failed: %s", exc)
        return {"error": str(exc), "status": "failed"}


def performer_node(state: GraphState) -> dict[str, Any]:
    """Run the Performer Agent to generate audio + timing data."""
    try:
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        script = CourseScript.model_validate(state["script"])
        timeline = run_performer_agent(script, client, state["job_id"])
        return {"timeline": timeline.model_dump(), "status": "performer_complete"}
    except Exception as exc:
        logger.error("Performer Agent failed: %s", exc)
        return {"error": str(exc), "status": "failed"}


def designer_node(state: GraphState) -> dict[str, Any]:
    """Run the Designer Agent to prepare Remotion assets."""
    try:
        script = CourseScript.model_validate(state["script"])
        timeline = TimelineData.model_validate(state["timeline"])
        output = run_designer_agent(script, timeline, state["job_id"])
        return {"designer_output": output, "status": "designer_complete"}
    except Exception as exc:
        logger.error("Designer Agent failed: %s", exc)
        return {"error": str(exc), "status": "failed"}


def editor_node(state: GraphState) -> dict[str, Any]:
    """Run the Editor Agent to produce the final MP4."""
    try:
        timeline = TimelineData.model_validate(state["timeline"])
        video_path = run_editor_agent(timeline, state["job_id"])
        return {"video_path": video_path, "status": "completed"}
    except Exception as exc:
        logger.error("Editor Agent failed: %s", exc)
        return {"error": str(exc), "status": "failed"}


# ── Conditional edges ────────────────────────────────────────────

def should_continue(state: GraphState) -> str:
    """Route to next node or END on failure."""
    if state.get("error"):
        return "end"
    return "continue"


# ── Build the graph ──────────────────────────────────────────────

def build_workflow() -> StateGraph:
    """Construct and compile the LangGraph workflow."""
    workflow = StateGraph(GraphState)

    # Add nodes
    workflow.add_node("brain", brain_node)
    workflow.add_node("performer", performer_node)
    workflow.add_node("designer", designer_node)
    workflow.add_node("editor", editor_node)

    # Set entry point
    workflow.set_entry_point("brain")

    # Add conditional edges
    workflow.add_conditional_edges(
        "brain",
        should_continue,
        {"continue": "performer", "end": END},
    )
    workflow.add_conditional_edges(
        "performer",
        should_continue,
        {"continue": "designer", "end": END},
    )
    workflow.add_conditional_edges(
        "designer",
        should_continue,
        {"continue": "editor", "end": END},
    )
    workflow.add_edge("editor", END)

    return workflow.compile()


# Pre-built compiled graph
app_workflow = build_workflow()
