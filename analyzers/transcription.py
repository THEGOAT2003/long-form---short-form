"""Run an installed local model. Keep optional AI imports off the rendering path."""

from ctypes import CDLL
from pathlib import Path
from typing import Callable

from core.transcript import Segment, Transcript, Word

BEAM_SIZE = 5


def _check_cuda():
    import ctranslate2

    if not ctranslate2.get_cuda_device_count():
        raise RuntimeError("No visible CUDA device")
    for library in ("libcudart.so.12", "libcublas.so.12", "libcudnn.so.9"):
        CDLL(library)


def transcribe_audio(audio: Path, *, source: str, duration: float, audio_index: int,
                     model_dir: Path, device: str, language: str | None,
                     progress: Callable[[str], None]) -> Transcript:
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise RuntimeError("Install requirements-transcription.txt in the project venv") from error

    if device not in ("auto", "cuda", "cpu"):
        raise ValueError(f"Unknown device: {device}")
    for filename in ("model.bin", "tokenizer.json", "config.json"):
        if not (model_dir / filename).is_file():
            raise ValueError(f"Missing local model file: {model_dir / filename}")

    def recognize(target: str) -> Transcript:
        if target == "cuda":
            _check_cuda()
        progress(f"Loading {model_dir.name} on {target}")
        model = WhisperModel(
            str(model_dir), device=target, local_files_only=True, cpu_threads=8,
            compute_type="float16" if target == "cuda" else "int8",
        )
        stream, info = model.transcribe(
            str(audio), language=language, beam_size=BEAM_SIZE, word_timestamps=True,
        )
        segments = []
        next_report = 0
        for item in stream:
            words = [Word(w.word, w.start, w.end, w.probability) for w in item.words or ()]
            segments.append(Segment(item.start, item.end, item.text, words))
            if item.end >= next_report:
                progress(f"Transcribed through {item.end:.1f} of {duration:.1f} seconds")
                next_report = item.end + 30
        return Transcript(
            source, duration, audio_index, model_dir.name, model.model.device,
            model.model.compute_type, BEAM_SIZE, info.language, info.language_probability,
            "".join(s.text for s in segments).strip(), segments,
        )

    if device == "auto":
        try:
            return recognize("cuda")
        except (RuntimeError, OSError) as error:
            progress(f"CUDA attempt failed ({error}). Restarting on CPU.")
        # Leave the exception scope to release any partial GPU result first.
        return recognize("cpu")
    return recognize(device)
