"""
Brain Agent — Content Intelligence

Takes a CourseInput and produces a validated CourseScript
by calling OpenAI GPT-4o with a Jinja2 prompt template.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from openai import OpenAI

from backend.schemas.models import CourseInput, CourseScript

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

_jinja_env = Environment(
    loader=FileSystemLoader(str(PROMPTS_DIR)),
    autoescape=False,
)


def _render_prompt(course_input: CourseInput) -> str:
    """Render the brain prompt template with the given input."""
    template = _jinja_env.get_template("brain_prompt.j2")
    return template.render(
        topic=course_input.topic,
        learning_objectives=course_input.learning_objectives,
        subtopics=course_input.subtopics,
    )


def run_brain_agent(
    course_input: CourseInput,
    client: OpenAI,
    *,
    max_retries: int = 2,
    model: str = "gpt-5",
) -> CourseScript:
    """
    Call GPT-4o to expand the course outline into a structured script.

    Retries up to `max_retries` times on validation failure.
    Falls back to a single-slide summary on final failure.
    """
    prompt = _render_prompt(course_input)

    last_error: Exception | None = None

    for attempt in range(1, max_retries + 1):
        logger.info("Brain Agent attempt %d/%d", attempt, max_retries)

        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert educational content creator. Output ONLY valid JSON.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=4096,
        )

        raw = response.choices[0].message.content or ""
        # Strip markdown code fences if the model wraps them
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()

        try:
            data = json.loads(raw)
            script = CourseScript.model_validate(data)
            logger.info("Brain Agent produced %d segments", len(script.segments))
            return script
        except Exception as exc:
            last_error = exc
            logger.warning("Validation failed (attempt %d): %s", attempt, exc)

    # ── Fallback: generate a minimal single-slide script ─────────
    logger.error("Brain Agent exhausted retries — using fallback. Last error: %s", last_error)
    return CourseScript(
        title=course_input.topic,
        segments=[
            {
                "id": "seg1",
                "type": "slide",
                "script": f"Welcome to {course_input.topic}. "
                + " ".join(course_input.learning_objectives[:3]),
                "visual": "bullet_points",
                "title": course_input.topic,
                "bullet_points": course_input.subtopics or ["Overview"],
            }
        ],
    )
