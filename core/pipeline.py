"""Coordinate one local video-to-clips job."""

import shutil
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable
from uuid import uuid4

from analyzers.audio import extract_audio
from analyzers.transcription import BEAM_SIZE, transcribe_audio
from core.transcript import Transcript
from storage.transcripts import CacheEntry
from core.config import Storage
from editing.media import LAYOUTS, probe_video, render_clip
from engines.podcast.selection import evenly_spaced_starts


@dataclass(frozen=True)
class SubtitleOptions:
    model: str = "turbo"
    language: str | None = None
    device: str = "auto"
    cache: bool = True
    refresh: bool = False
    style: str = "classic"
    export_srt: bool = True


def generate_clips(
    source: Path, storage: Storage, duration: float, count: int, layout: str,
    *, transcript: Transcript | None = None, subtitles: SubtitleOptions | None = None,
    progress: Callable[[str], None] = lambda message: None,
    rendering: Callable[[int, int], None] = lambda index, total: None,
) -> list[Path]:
    if layout not in LAYOUTS:
        raise ValueError(f"Unknown layout: {layout}")
    source = storage.resolve_source(source)
    if not source.is_file():
        raise ValueError(f"Video file does not exist: {source}")

    metadata = probe_video(source)
    starts = evenly_spaced_starts(metadata.duration, duration, count)
    if subtitles is not None and transcript is None:
        transcript = transcribe_video(
            source, storage, model=subtitles.model, device=subtitles.device,
            language=subtitles.language, cache=subtitles.cache, refresh=subtitles.refresh,
            progress=progress,
        )
    output_dir = storage.output_dir.resolve()
    temp_dir = storage.temp_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)
    job = output_dir / f"clips-{uuid4().hex}"
    names = [f"clip-{index:03d}.mp4" for index in range(1, count + 1)]

    with TemporaryDirectory(prefix="ai-clipper-", dir=temp_dir) as work:
        exports = []
        for index, (start, name) in enumerate(zip(starts, names, strict=True), 1):
            rendering(index, count)
            video = Path(work) / name
            exports.append(video)
            if transcript is None:
                render_clip(source, video, metadata, start, duration, layout)
                continue

            from editing.subtitles import generate_cues, to_ass, to_srt

            cues = generate_cues(transcript, start, duration)
            if subtitles is None or subtitles.export_srt:
                srt = video.with_suffix(".srt")
                srt.write_text(to_srt(cues), encoding="utf-8")
                exports.append(srt)
            style = subtitles.style if subtitles else "classic"
            render_clip(source, video, metadata, start, duration, layout,
                        ass=to_ass(cues, style) if cues else None)

        # Stage on the destination filesystem so publishing the batch is atomic
        # even when temporary storage and exports use different drives.
        with TemporaryDirectory(prefix=".ai-clipper-", dir=output_dir) as staging:
            batch = Path(staging) / "batch"
            batch.mkdir()
            for artifact in exports:
                shutil.move(artifact, batch / artifact.name)
            batch.rename(job)

    progress(f"Exported {count} clip(s) to {job}")
    return [job / name for name in names]


def transcribe_video(source: Path, storage: Storage, *, model: str = "turbo",
                     device: str = "auto", language: str | None = None,
                     cache: bool = True, refresh: bool = False,
                     progress: Callable[[str], None] = lambda message: None) -> Transcript:
    if model not in ("small", "turbo"):
        raise ValueError(f"Unknown model: {model}")
    source = storage.resolve_source(source)
    if not source.is_file():
        raise ValueError(f"Video file does not exist: {source}")
    metadata = probe_video(source)
    if metadata.audio_index is None:
        raise ValueError("The source has no audio track to transcribe.")
    entry = None
    if cache:
        progress("Checking transcript cache")
        entry = CacheEntry.identify(
            storage.transcript_dir, source, audio_index=metadata.audio_index,
            model_dir=storage.model_dir / model, device=device, language=language,
            beam_size=BEAM_SIZE,
        )
        if not refresh:
            cached = entry.load()
            if cached is not None:
                progress(f"Reusing transcript from {entry.path}")
                return cached
    storage.temp_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="ai-clipper-", dir=storage.temp_dir) as work:
        audio = Path(work) / "speech.wav"
        progress("Extracting audio")
        extract_audio(source, metadata.audio_index, audio)
        result = transcribe_audio(
            audio, source=source.name, duration=metadata.duration,
            audio_index=metadata.audio_index, model_dir=storage.model_dir / model,
            language=language, device=device, progress=progress,
        )
        if entry is not None:
            entry.save(result)
            progress(f"Saved transcript to {entry.path}")
        progress(f"Finished with {len(result.segments)} segments")
        return result


def export_captions(transcript: Transcript, storage: Storage, start: float,
                    duration: float, style: str = "classic") -> tuple[Path, Path]:
    from editing.subtitles import generate_cues, to_ass, to_srt

    cues = generate_cues(transcript, start, duration)
    if not cues:
        raise ValueError("No speech found in the selected interval.")
    output = storage.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    job = output / f"captions-{uuid4().hex}"
    with TemporaryDirectory(prefix=".ai-clipper-", dir=output) as staging:
        batch = Path(staging) / "batch"
        batch.mkdir()
        (batch / "captions.srt").write_text(to_srt(cues), encoding="utf-8")
        (batch / "captions.ass").write_text(to_ass(cues, style), encoding="utf-8")
        batch.rename(job)
    return job / "captions.srt", job / "captions.ass"
