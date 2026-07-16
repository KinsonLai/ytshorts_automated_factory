"""LLM tool schemas for the function-calling loop.

These JSON schemas are passed to the OpenAI-compatible API so the model can
call ``search_trends`` and ``submit_video_specification`` during generation.
"""

from __future__ import annotations

from typing import Any

AGENT_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_trends",
            "description": "Search the web for the latest viral trends, news, or facts.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query, e.g. 'latest AI news June 2026'",
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "submit_video_specification",
            "description": "Submit the final script and metadata for the video.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Viral title under 60 characters ending in #shorts",
                    },
                    "script": {
                        "type": "string",
                        "description": "Exact spoken text, 60-80 words.",
                    },
                    "description": {
                        "type": "string",
                        "description": "Description with hashtags.",
                    },
                    "hook_text": {
                        "type": "string",
                        "description": "2-4 word hook for the on-screen overlay.",
                    },
                    "image_query": {
                        "type": "string",
                        "description": (
                            "3-4 visual queries separated by '|' "
                            "matching script sections."
                        ),
                    },
                    "enrichment": {
                        "type": "object",
                        "description": "Optional engagement overlays.",
                        "properties": {
                            "countdown_enabled": {
                                "type": "boolean",
                                "description": "Add countdown timer at end.",
                            },
                            "quiz_question": {
                                "type": "string",
                                "description": "Quiz question for engagement overlay.",
                            },
                            "quiz_answer": {
                                "type": "string",
                                "description": "Correct answer shown after a pause.",
                            },
                            "progress_bar": {
                                "type": "boolean",
                                "description": "Add progress bar at bottom.",
                            },
                            "lower_third": {
                                "type": "string",
                                "description": "Lower-third text for branding.",
                            },
                        },
                    },
                },
                "required": [
                    "title", "script", "description", "hook_text", "image_query",
                ],
            },
        },
    },
]
