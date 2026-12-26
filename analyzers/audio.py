"""Prepare the same audio track used for clip export."""

from pathlib import Path

from editing.media import run_media


def extract_audio(source: Path, audio_index: int, destination: Path) -> None:
    # Preserve the source timeline, including any initial audio delay.
    run_media([
        "ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(source),
        "-map", f"0:{audio_index}", "-af", "aresample=16000:async=1:first_pts=0",
        "-ac", "1", "-c:a", "pcm_s16le", str(destination),
    ])
