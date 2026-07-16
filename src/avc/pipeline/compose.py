"""Video compositing -- the core rendering engine.

Takes TTS audio, a background video, images, subtitles, and optional
enrichment overlays and composites them into a final 9:16 Short.
"""

from __future__ import annotations

import os
import random
import subprocess
from pathlib import Path
from typing import Sequence

from moviepy.editor import (
    AudioFileClip, ColorClip, CompositeAudioClip, CompositeVideoClip,
    ImageClip, TextClip, VideoFileClip, concatenate_videoclips,
)
from moviepy.video.tools.subtitles import SubtitlesClip

from avc.config import settings
from avc.logging import get_logger
from avc.models.enrichment import EnrichmentConfig
from avc.pipeline.enrich import (
    create_countdown_timer, create_lower_third, create_progress_bar,
    create_quiz_overlay, create_watermark,
)
from avc.pipeline.images import download_images
from avc.pipeline.subtitles import make_subtitle_clip, parse_srt_segments

log = get_logger(__name__)


def get_video_duration(file_path: str | Path) -> float:
    """Return video duration in seconds via ffprobe."""
    file_path = str(file_path)
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Video not found: {file_path}")
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", file_path,
        ],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError(f"ffprobe failed for {file_path}")
    return float(result.stdout.strip())


def get_video_dimensions(file_path: str | Path) -> tuple[int | None, int | None]:
    """Return (width, height) via ffprobe."""
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height",
                "-of", "csv=p=0", str(file_path),
            ],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        w, h = result.stdout.strip().split(",")
        return int(w), int(h)
    except Exception:
        return None, None


def extract_random_chunk(
    input_video: str | Path, output_chunk: str | Path, duration: float = 60
) -> str | None:
    """Extract a random duration-length chunk from input_video via ffmpeg."""
    input_video = str(input_video)
    output_chunk = str(output_chunk)
    if not os.path.exists(input_video):
        log.error("chunk.not_found", path=input_video)
        return None
    total = get_video_duration(input_video)
    max_start = max(0, total - duration)
    if max_start <= 0:
        log.error("chunk.too_short", total=total, needed=duration)
        return None
    start = random.uniform(0, max_start)
    log.info("chunk.extract", start=start, duration=duration)
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", str(start), "-i", input_video,
            "-t", str(duration), "-c", "copy", output_chunk,
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return output_chunk if os.path.exists(output_chunk) else None


def get_snapshot(video_path: str | Path, time_sec: float, output_jpg: str | Path) -> bool:
    """Extract a single JPEG frame from video_path at time_sec."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", str(time_sec), "-i", str(video_path),
            "-vframes", "1", "-q:v", "2", str(output_jpg),
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return os.path.exists(str(output_jpg))


def create_video(
    audio_file: str | Path,
    bg_video: str | Path,
    output_file: str | Path,
    hook_text: str = "Wait for it...",
    srt_file: str | Path = "voice.srt",
    image_query: str = "parkour",
    bg_music: str | Path | None = None,
    enrichment: EnrichmentConfig | None = None,
    subtitle_color: str = "yellow",
    watermark_text: str = "",
    temp_dir: str | Path = "temp",
) -> str:
    """Composite the final 9:16 Short from all generated assets.

    Pipeline:
    1. Extract 2-4 random chunks from bg_video with cross-fades.
    2. Crop to 9:16.
    3. Layer hook text, synced subtitles, images matched to subtitle segments.
    4. Add optional enrichment overlays (quiz, countdown, etc.).
    5. Mix background music at 12% volume.
    6. Encode with libx264 at 8 Mbps.
    """
    if enrichment is None:
        enrichment = EnrichmentConfig()

    audio_file = str(audio_file)
    bg_video = str(bg_video)
    output_file = str(output_file)
    srt_file = str(srt_file)
    temp_dir = Path(temp_dir)
    temp_dir.mkdir(parents=True, exist_ok=True)

    log.info("compose.start", hook=hook_text, bg_video=bg_video)

    temp_files: list[Path] = []
    audio = None
    full_bg = None
    final_video = None
    image_paths: list[Path] = []

    try:
        audio = AudioFileClip(audio_file)
        total_duration = audio.duration

        # split total duration into 2-4 segments
        num_clips = random.randint(2, 4)
        clip_durations: list[float] = []
        remaining = total_duration
        for j in range(num_clips):
            if j == num_clips - 1:
                clip_durations.append(remaining)
            else:
                portion = max(3.0, remaining * random.uniform(0.25, 0.45))
                clip_durations.append(portion)
                remaining -= portion

        bg_segments: list[VideoFileClip] = []
        for j, seg_dur in enumerate(clip_durations):
            chunk_file = temp_dir / f"bg_{j}.mp4"
            temp_files.append(chunk_file)
            extract_random_chunk(
                bg_video, chunk_file, duration=max(65, int(seg_dur) + 5)
            )
            if not chunk_file.exists():
                raise RuntimeError(f"Failed to extract chunk {j}")
            bg_segments.append(VideoFileClip(str(chunk_file)).subclip(0, seg_dur))

        for j in range(1, len(bg_segments)):
            bg_segments[j] = bg_segments[j].crossfadein(0.4)
        full_bg = concatenate_videoclips(bg_segments, method="compose", padding=-0.4)

        w, h = full_bg.size
        target_w = int(h * 9 / 16)
        x_center = w / 2
        full_bg = full_bg.crop(
            x1=x_center - target_w / 2, y1=0,
            x2=x_center + target_w / 2, y2=h,
        )
        full_bg = full_bg.subclip(0, total_duration)

        # hook text overlay
        hook_fs = 32
        hook_clip = TextClip(
            hook_text, fontsize=hook_fs, color="white", font="Arial-Bold",
            stroke_width=0, size=(target_w * 0.88, None),
            method="caption", align="center",
        )
        hook_clip = hook_clip.set_position(("center", 0.04), relative=True).set_duration(1.8)

        # images synced to subtitle segments
        image_clips: list[ImageClip] = []
        image_paths = download_images(image_query, temp_dir, max_results=4)
        if image_paths and os.path.exists(srt_file):
            try:
                srt_segments = parse_srt_segments(srt_file)
                num_images = len(image_paths)
                num_segs = len(srt_segments)
                if num_segs >= num_images and num_segs > 0:
                    step = num_segs / num_images
                    indices = [int(i * step) for i in range(num_images)]
                else:
                    indices = list(range(min(num_segs, num_images)))
                for i, seg_idx in enumerate(indices):
                    if i >= len(image_paths):
                        break
                    seg_start, seg_end, _ = srt_segments[seg_idx]
                    seg_dur = max(seg_end - seg_start, 1.5)
                    clip = ImageClip(str(image_paths[i])).set_duration(seg_dur)
                    clip = clip.resize(width=target_w * 0.55)
                    clip = clip.set_position(("center", 0.18), relative=True)
                    clip = clip.set_start(seg_start)
                    image_clips.append(clip)
                log.info("compose.images_placed", count=len(image_clips))
            except Exception as exc:
                log.warning("compose.image_error", error=str(exc))

        # subtitles
        try:
            def _make_sub(txt):
                return make_subtitle_clip(txt, target_w, color=subtitle_color)
            subtitles = SubtitlesClip(srt_file, _make_sub)
            if subtitles.subtitles:
                subtitles = subtitles.set_position(("center", "center"))
            else:
                subtitles = ColorClip(
                    size=(target_w, h), color=(0, 0, 0, 0)
                ).set_duration(audio.duration)
        except Exception as exc:
            log.warning("compose.subtitles_error", error=str(exc))
            subtitles = ColorClip(
                size=(target_w, h), color=(0, 0, 0, 0)
            ).set_duration(audio.duration)

        clips = [full_bg, hook_clip]
        if image_clips:
            clips.extend(image_clips)
        clips.append(subtitles)

        # enrichment overlays
        if enrichment.progress_bar:
            bar = create_progress_bar(audio.duration, target_w)
            if bar:
                clips.append(bar)
        if enrichment.countdown_enabled:
            offset = max(0, audio.duration - 5)
            timer = create_countdown_timer(5, target_w, start_offset=offset)
            if timer:
                clips.append(timer)
        if enrichment.has_quiz:
            quiz = create_quiz_overlay(
                enrichment.quiz_question, enrichment.quiz_answer,
                audio.duration, target_w,
            )
            if quiz:
                clips.append(quiz)
        if enrichment.lower_third:
            lt = create_lower_third(enrichment.lower_third, audio.duration, target_w)
            if lt:
                clips.append(lt)
        if watermark_text:
            wm = create_watermark(watermark_text, audio.duration, target_w)
            if wm:
                clips.append(wm)

        final_video = CompositeVideoClip(clips)

        # audio mixing
        if bg_music and os.path.exists(str(bg_music)):
            try:
                music = AudioFileClip(str(bg_music)).volumex(0.12)
                if music.duration < audio.duration:
                    music = music.loop(duration=audio.duration)
                else:
                    music = music.subclip(0, audio.duration)
                final_video = final_video.set_audio(CompositeAudioClip([audio, music]))
                log.info("compose.music_mixed")
            except Exception as exc:
                log.warning("compose.music_error", error=str(exc))
                final_video = final_video.set_audio(audio)
        else:
            final_video = final_video.set_audio(audio)

        Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        final_video.write_videofile(
            output_file, fps=30, codec="libx264", audio_codec="aac",
            bitrate="8000k", preset="medium", logger=None,
        )
        log.info("compose.done", output=output_file)

    finally:
        for obj in (audio, full_bg, final_video):
            if obj is not None:
                try:
                    obj.close()
                except Exception:
                    pass
        for tf in temp_files:
            try:
                tf.unlink(missing_ok=True)
            except Exception:
                pass
        for ip in image_paths:
            try:
                ip.unlink(missing_ok=True)
            except Exception:
                pass

    return output_file
