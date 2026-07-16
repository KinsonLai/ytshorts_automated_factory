"""The agent orchestrator -- runs the LLM tool-calling loop and delegates
to pipeline stages (TTS, images, compose, upload).
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from typing import Any

from openai import OpenAI

from avc.agent.prompts import load_system_prompt
from avc.agent.tools import AGENT_TOOLS
from avc.config import settings
from avc.logging import get_logger
from avc.models.enrichment import EnrichmentConfig
from avc.models.video_spec import VideoSpec, VideoSpecCreate
from avc.pipeline.compose import create_video
from avc.pipeline.music import download_background_music
from avc.pipeline.research import search_trends
from avc.pipeline.tts import generate_audio

log = get_logger(__name__)


class AgentOrchestrator:
    """Orchestrates a full generation cycle.

    Usage::

        agent = AgentOrchestrator()
        spec = agent.generate_spec(custom_instructions="focus on AI news")
        agent.render(spec)
        agent.upload(spec, "outputs/final_short.mp4")
    """

    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        self.model = model or settings.ai_model
        self._api_key = api_key or settings.openrouter_api_key
        self._client: OpenAI | None = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            self._client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=self._api_key or "dummy",
            )
        return self._client

    def generate_spec(self, custom_instructions: str = "") -> VideoSpec | None:
        """Run the LLM tool-calling loop and return a validated VideoSpec."""
        system_prompt = load_system_prompt(custom_instructions)
        today = datetime.now().strftime("%A, %B %d, %Y")
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"Today is {today}. Create today's viral YouTube Short. "
                    "Call the search tool to find a trend from the last 24-48 hours, "
                    "then submit the final video specification."
                ),
            },
        ]

        spec_data: dict[str, Any] | None = None
        while True:
            log.info("agent.thinking")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=AGENT_TOOLS,
                tool_choice="auto",
            )
            msg = response.choices[0].message
            messages.append(msg)

            if not msg.tool_calls:
                break

            for tc in msg.tool_calls:
                fn = tc.function.name
                args = json.loads(tc.function.arguments)
                if fn == "search_trends":
                    result = search_trends(args["query"])
                    messages.append({
                        "role": "tool", "tool_call_id": tc.id,
                        "name": fn, "content": result,
                    })
                elif fn == "submit_video_specification":
                    spec_data = args
                    messages.append({
                        "role": "tool", "tool_call_id": tc.id,
                        "name": fn, "content": "Accepted.",
                    })
                    break

            if spec_data:
                break

        if not spec_data:
            log.error("agent.no_spec")
            return None

        spec = VideoSpec(
            id=f"spec_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            **VideoSpecCreate(**spec_data).model_dump(),
        )
        log.info("agent.spec_created", spec_id=spec.id, title=spec.title)
        return spec

    def render(
        self,
        spec: VideoSpec,
        output_path: str | None = None,
        bg_video: str | None = None,
        subtitle_color: str = "yellow",
        watermark_text: str = "",
    ) -> str:
        """Run TTS, image download, music, and video compositing."""
        output_dir = settings.output_path
        output_path = output_path or str(output_dir / "final_short.mp4")
        bg_video = bg_video or settings.bg_video

        audio_path = str(output_dir / f"{spec.id}.mp3")
        srt_path = str(output_dir / f"{spec.id}.srt")
        temp_dir = settings.project_root / "temp" / spec.id

        log.info("agent.render_start", spec_id=spec.id)
        asyncio.run(generate_audio(spec.script, audio_path, srt_path))

        bg_music = download_background_music(
            output_path=str(output_dir / f"{spec.id}_music.mp3")
        )

        output = create_video(
            audio_file=audio_path,
            bg_video=bg_video,
            output_file=output_path,
            hook_text=spec.hook_text,
            srt_file=srt_path,
            image_query=spec.image_query,
            bg_music=bg_music,
            enrichment=spec.enrichment,
            subtitle_color=subtitle_color,
            watermark_text=watermark_text,
            temp_dir=temp_dir,
        )
        log.info("agent.render_done", spec_id=spec.id, output=output)
        return output

    def upload(self, spec: VideoSpec, video_path: str) -> tuple[str, str] | None:
        """Upload the rendered video to YouTube (if auto_upload is enabled)."""
        if not settings.auto_upload:
            log.info("agent.upload_skipped")
            return None
        from avc.upload.youtube import upload_to_youtube
        result = upload_to_youtube(video_path, spec.title, spec.description)
        log.info("agent.upload_done", url=result[1])
        return result
