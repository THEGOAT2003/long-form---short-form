# AI Clipper

AI Clipper is a planned local tool for turning long podcast recordings into ranked, subtitled vertical clips for TikTok, Instagram Reels, and YouTube Shorts. The project is in Phase 1. The first implementation milestone is extracting a manually selected video segment and verifying its video and audio streams.

## Development environment

Develop in Ubuntu on WSL 2 with the source tree and Python virtual environment on the Linux filesystem. The foundation uses Python 3.12, Git, FFmpeg for media processing, and FFprobe for inspecting media streams and duration.

```bash
.venv/bin/python --version
git --version
ffmpeg -version
ffprobe -version
nvidia-smi
```

Using `.venv/bin/python` runs the project interpreter directly. For interactive work, run `source .venv/bin/activate` from the project root.

## Project documents

- [Project specification](docs/PROJECT_SPEC.md)
- [Architecture and storage](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Progress and environment findings](docs/PROGRESS.md)
- [Development instructions](AGENTS.md)
