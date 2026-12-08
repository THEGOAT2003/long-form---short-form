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

Connect the drive and confirm that Windows assigns it the letter E:. In the **Ubuntu WSL terminal**, check whether it is mounted. If the check reports no mount, run the two mount commands and check again.

```bash
findmnt --mountpoint /mnt/e
sudo mkdir -p /mnt/e
sudo mount -t drvfs E: /mnt/e
findmnt --mountpoint /mnt/e
```

[Microsoft WSL drive mounting guide](https://learn.microsoft.com/windows/wsl/wsl2-mount-disk#differences-between-mounting-an-external-drive-with-windows-formatting-versus-linux-formatting)

Keep actual machine paths in the ignored `.env.local` file. Use the existing profile, or create one with paths for your drive.

```bash
export AI_CLIPPER_INPUT_DIR='/mnt/e/media/input'
export AI_CLIPPER_OUTPUT_DIR='/mnt/e/media/output'
export AI_CLIPPER_TEMP_DIR='/mnt/e/media/temp'
export GRADIO_TEMP_DIR="$PWD/tmp/gradio"
```

From the project root in the Ubuntu WSL terminal, start Gradio. Re-source the profile in each new terminal.

```bash
source .env.local
.venv/bin/python -m app.ui
```

Open [the local app](http://127.0.0.1:7860). Enter a filename from the configured input directory in the local path field to read directly from the drive. The output and render temporary directories must be writable.

#### Preview cache and cleanup

Gradio copies previews into its cache and preserves file timestamps. The tested Windows-mounted drive rejected that timestamp operation, so the profile puts `GRADIO_TEMP_DIR` on the native Linux filesystem. Input, exports, and FFmpeg scratch can stay on E:.

Render scratch is removed on ordinary completion or failure. After a forced shutdown, check for abandoned `ai-clipper-*` scratch and `.ai-clipper-*` staging directories with the app stopped. Gradio cleans eligible cache entries while it runs, but old cache files may remain after interrupted runs. Export batches remain until manually reviewed and removed. This includes the extra padded batch produced before the cache workaround. Keep original input videos intact.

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
