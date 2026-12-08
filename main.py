"""Command-line entry point for the podcast clipping proof of concept."""

import argparse
from pathlib import Path

from core.config import Storage
from core.pipeline import generate_clips
from editing.media import LAYOUTS, MediaError


def main() -> None:
    defaults = Storage.from_environment()
    parser = argparse.ArgumentParser(description="Generate evenly spaced vertical podcast clips.")
    parser.add_argument("video", type=Path, help="Absolute path or name relative to the input directory.")
    parser.add_argument("--duration", type=float, default=30, help="Clip duration in seconds (default: 30).")
    parser.add_argument("--count", type=int, default=3, help="Number of clips (default: 3).")
    parser.add_argument("--layout", choices=LAYOUTS, default="crop")
    parser.add_argument("--input-dir", type=Path, default=defaults.input_dir)
    parser.add_argument("--output-dir", type=Path, default=defaults.output_dir)
    parser.add_argument("--temp-dir", type=Path, default=defaults.temp_dir)
    args = parser.parse_args()
    storage = Storage(args.input_dir, args.output_dir, args.temp_dir)

    try:
        clips = generate_clips(args.video, storage, args.duration, args.count, args.layout)
    except (MediaError, OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    for clip in clips:
        print(clip)


if __name__ == "__main__":
    main()
