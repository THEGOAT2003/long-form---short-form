# AI Clipper

AI Clipper turns a local podcast video into multiple vertical clips. The proof of concept uses evenly spaced timestamps and exports 1080 × 1920 MP4s using CPU-based FFmpeg.

## Run from the Ubuntu terminal

Use Python 3.12 and FFmpeg with FFprobe, libx264, and AAC. Put a video in `inputs/` or pass its absolute path.

```bash
.venv/bin/python main.py episode.mp4 --count 3 --duration 30 --layout crop
```

`crop` fills the frame and trims the edges. `pad` fits the full image and adds black bars as needed. The default audio track (or the first audio track if none is marked default) is encoded as AAC. A single clip is centered. Multiple clips span the timeline, including the first and last possible starts. Choose a clip count and duration that fit without overlap.

## Gradio interface

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m app.ui
```

Open [the local app](http://127.0.0.1:7860). Upload a video or enter a local path, set the count, duration and layout, and click **Generate clips**. Use the local-path field for large files to avoid an extra upload copy. Open a clip in the gallery to preview it. Generated files are saved with numbered filenames in a unique batch under the export directory.

## Storage

| Environment variable | Default | CLI override |
| --- | --- | --- |
| `AI_CLIPPER_INPUT_DIR` | `inputs/` | `--input-dir` |
| `AI_CLIPPER_OUTPUT_DIR` | `exports/` | `--output-dir` |
| `AI_CLIPPER_TEMP_DIR` | `tmp/` | `--temp-dir` |

Defaults are relative to the working directory. Export and temporary directories are created when needed. Use a dedicated export directory for Gradio, which serves previews on loopback. Render scratch files are cleaned at the end of each job. Gradio sweeps its upload and preview cache hourly for entries older than 24 hours while running. Exported clips remain on disk.

### External storage on WSL

Create an ignored `.env.local` with the paths for your drive. Replace the sample paths below with the directories you want to use.

```bash
export AI_CLIPPER_INPUT_DIR='/mnt/<drive>/media/input'
export AI_CLIPPER_OUTPUT_DIR='/mnt/<drive>/media/output'
export AI_CLIPPER_TEMP_DIR='/mnt/<drive>/media/temp'
export GRADIO_TEMP_DIR="$PWD/tmp/gradio"
```

Run `source .env.local` in the Ubuntu project terminal before starting either the CLI or Gradio. Re-run it in each new terminal. In Gradio, enter a filename from the input directory in the local path field to read directly from the drive. The output and temporary directories must be writable. Keep the optional `GRADIO_TEMP_DIR` on the Linux filesystem when the Windows-mounted drive does not support Gradio's cache metadata operations.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Tests generate their own audiovisual fixture, exercise the CLI in both layouts, and verify dimensions, audio, duration and decoding. They also cover invalid selection settings and cleanup after a failed render.

## Project documents

- [Project specification](docs/PROJECT_SPEC.md)
- [Architecture and storage](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Progress and environment findings](docs/PROGRESS.md)
- [Development instructions](AGENTS.md)
