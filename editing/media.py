"""Probe media and render vertical clips using local FFmpeg tools."""

import json
import math
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

WIDTH = 1080
HEIGHT = 1920
LAYOUTS = ("crop", "pad")


class MediaError(Exception):
    """A media tool could not read or render a file."""


@dataclass(frozen=True)
class VideoMetadata:
    duration: float
    width: int
    height: int
    video_index: int
    audio_index: int | None


def run_media(command: list[str], *, cwd: Path | None = None) -> str:
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=True)
    except FileNotFoundError as error:
        raise MediaError(f"{command[0]} is required on PATH.") from error
    except subprocess.CalledProcessError as error:
        raise MediaError(f"{command[0]} failed: {error.stderr.strip()}") from error
    return result.stdout


def probe_video(source: Path) -> VideoMetadata:
    response = run_media([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json",
        str(source),
    ])
    metadata = json.loads(response)
    streams = metadata.get("streams", [])
    video = next(
        (stream for stream in streams if stream["codec_type"] == "video"
         and not stream.get("disposition", {}).get("attached_pic")),
        None,
    )
    if video is None:
        raise MediaError("The source has no playable video stream.")
    audio_streams = [stream for stream in streams if stream["codec_type"] == "audio"]
    audio = next(
        (stream for stream in audio_streams if stream.get("disposition", {}).get("default")),
        audio_streams[0] if audio_streams else None,
    )
    for value in (video.get("duration"), metadata.get("format", {}).get("duration")):
        try:
            duration = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(duration) and duration > 0:
            return VideoMetadata(
                duration, video["width"], video["height"], video["index"],
                audio["index"] if audio is not None else None,
            )
    raise MediaError("FFprobe could not determine the video duration.")


def render_clip(
    source: Path, destination: Path, metadata: VideoMetadata,
    start: float, duration: float, layout: str, *, ass: str | None = None,
) -> None:
    if layout == "crop":
        # Scale based on display aspect ratio, including non-square input pixels.
        scale = f"scale='max({WIDTH},ceil({HEIGHT}*dar/2)*2)':'max({HEIGHT},ceil({WIDTH}/dar/2)*2)'"
        frame = f"crop={WIDTH}:{HEIGHT}"
    elif layout == "pad":
        scale = f"scale='max(2,min({WIDTH},floor({HEIGHT}*dar/2)*2))':'max(2,min({HEIGHT},floor({WIDTH}/dar/2)*2))'"
        frame = f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2"
    else:
        raise ValueError(f"Unknown layout: {layout}")

    # A fixed scratch filename keeps user paths out of FFmpeg filter syntax.
    # Input seeking already produces clip-relative timestamps.
    if ass is not None:
        frame += ",ass=captions.ass"

    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
        "-ss", f"{start:.6f}", "-i", str(source.resolve()), "-t", f"{duration:.6f}",
        "-map", f"0:{metadata.video_index}",
    ]
    if metadata.audio_index is not None:
        command.extend(["-map", f"0:{metadata.audio_index}", "-c:a", "aac", "-b:a", "160k"])
    command.extend([
        "-vf", f"{scale},setsar=1,{frame}", "-filter_threads", "2",
        "-c:v", "libx264", "-threads", "4", "-preset", "veryfast",
        "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-map_metadata", "-1", "-map_chapters", "-1", str(destination.absolute()),
    ])
    if ass is None:
        run_media(command)
    else:
        with TemporaryDirectory(dir=destination.parent) as scratch:
            (Path(scratch) / "captions.ass").write_text(ass, encoding="utf-8")
            run_media(command, cwd=Path(scratch))
