"""Command-line entry point for the podcast clipping proof of concept."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from core.config import Storage
from core.pipeline import generate_clips, transcribe_video, export_captions
from editing.media import LAYOUTS, MediaError


def main() -> None:
    defaults = Storage.from_environment()
    parser = argparse.ArgumentParser(description="Generate vertical clips or transcribe a local recording.")
    parser.add_argument("video", type=Path, help="Absolute path or name relative to the input directory.")
    parser.add_argument("--duration", type=float, default=30, help="Clip duration in seconds (default: 30).")
    parser.add_argument("--count", type=int, default=3, help="Number of clips (default: 3).")
    parser.add_argument("--layout", choices=LAYOUTS, default="crop")
    parser.add_argument("--input-dir", type=Path, default=defaults.input_dir)
    parser.add_argument("--output-dir", type=Path, default=defaults.output_dir)
    parser.add_argument("--temp-dir", type=Path, default=defaults.temp_dir)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--subtitles", action="store_true", help="Burn captions into each MP4 and export matching SRT files.")
    mode.add_argument("--captions", action="store_true", help="Export SRT and ASS for one interval.")
    parser.add_argument("--start", type=float, default=0, help="Caption interval start in seconds.")
    mode.add_argument("--transcribe", action="store_true", help="Write transcript JSON to stdout instead of rendering clips.")
    parser.add_argument("--model", choices=("small", "turbo"), default="turbo")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--language", default="auto", help="Whisper language code or auto")
    parser.add_argument("--model-dir", type=Path, default=defaults.model_dir)
    parser.add_argument("--transcript-dir", type=Path, default=defaults.transcript_dir)
    cache = parser.add_mutually_exclusive_group()
    cache.add_argument("--refresh-transcript", action="store_true", help="Replace this cached variant after success.")
    cache.add_argument("--no-cache", action="store_true", help="Skip transcript cache reads and writes.")
    args = parser.parse_args()
    storage = Storage(args.input_dir, args.output_dir, args.temp_dir, args.model_dir,
                      args.transcript_dir)

    try:
        result = None
        if args.transcribe or args.captions or args.subtitles:
            result = transcribe_video(
                args.video, storage, model=args.model, device=args.device,
                language=None if args.language == "auto" else args.language,
                cache=not args.no_cache, refresh=args.refresh_transcript,
                progress=lambda message: print(message, file=sys.stderr, flush=True),
            )
            if args.captions:
                for path in export_captions(result, storage, args.start, args.duration):
                    print(path)
                return
            if args.transcribe:
                print(json.dumps(asdict(result), ensure_ascii=False, allow_nan=False, indent=2))
                return
        clips = generate_clips(args.video, storage, args.duration, args.count, args.layout,
                               transcript=result)
    except (MediaError, RuntimeError, OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    for clip in clips:
        print(clip)


if __name__ == "__main__":
    main()
