"""Measure one local Whisper run on a WAV file in a fresh WSL process."""

import argparse
import resource
import wave
from pathlib import Path
from time import perf_counter

from faster_whisper import WhisperModel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path)
    parser.add_argument("device", choices=["cpu", "cuda"])
    parser.add_argument("--model", default="models/small")
    args = parser.parse_args()
    with wave.open(str(args.audio)) as audio:
        duration = audio.getnframes() / audio.getframerate()
    if not duration:
        parser.error("Empty WAV file")

    start = perf_counter()
    model = WhisperModel(
        args.model, device=args.device, cpu_threads=8, local_files_only=True,
        compute_type="int8" if args.device == "cpu" else "float16",
    )
    loaded = perf_counter()
    segments, info = model.transcribe(str(args.audio), word_timestamps=True, beam_size=5)
    words = [word for segment in segments for word in segment.words]
    elapsed = perf_counter() - loaded
    if not words:
        parser.error("No words recognized")
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(model.model.device, model.model.compute_type, info.language)
    print(f"Load {loaded-start:.3f}s, inference {elapsed:.3f}s, RTF {elapsed/duration:.4f}")
    print(f"Peak RSS {peak:.1f} MiB, words {len(words)}, "
          f"nonpositive durations {sum(w.end <= w.start for w in words)}")


if __name__ == "__main__":
    main()
