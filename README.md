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

### Subtitle controls

For GPU jobs load the WSL library paths described under transcription before starting the app. **Generate subtitles** is off by default. Turn it on to choose the language, model and processing device. Auto-detect, Large-v3-turbo and automatic device selection are the defaults. Auto can fall back to CPU. GPU (CUDA) requires working CUDA libraries on a cache miss.

Leave **Reuse saved transcript** checked for normal jobs. Uncheck it to regenerate and replace that transcript variant. Classic keeps the existing white captions. Yellow changes the text colour with the same outline. Disabling **Export SRT files** leaves burned-in captions in the MP4 and suppresses separate clip SRT downloads. The full-recording cache is independent. Check the processing log for cache use, fallback and the output folder. Generation jobs run one at a time.

The corresponding CLI options are `--subtitle-style classic` or `--subtitle-style yellow`, `--no-srt` with `--subtitles`, and `--refresh-transcript` to skip reuse. Progress goes to stderr, leaving stdout available for file paths or JSON.

```bash
.venv/bin/python main.py episode.mp4 --count 3 --duration 30 --layout crop --subtitles --model small --language auto --device auto
```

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

## Local transcription benchmark (Ubuntu WSL, Python 3.12)

The benchmark is separate from the clip generator. Install the optional packages in the project environment. Download the multilingual small model once. Use a private 45-second speech sample in mono PCM WAV format. Run from the repository root in normal WSL with GPU access.

```bash
.venv/bin/python -m pip install -r requirements-transcription.txt
.venv/bin/python -m pip check
mkdir -p models/small tmp/stage2
for file in config.json tokenizer.json vocabulary.txt model.bin; do
  curl -fL "https://huggingface.co/Systran/faster-whisper-small/resolve/536b0662742c02347bc0e980a01041f333bce120/$file" -o "models/small/$file" || break
done
echo '3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671  models/small/model.bin' | sha256sum -c -
```

After the checksum passes, reuse the existing sample or create it once with
`ffmpeg -n -ss 60 -i episode.mp4 -t 45 -map 0:a:0 -ar 16000 -ac 1 tmp/stage2/sample.wav`.
Replace the input filename with your podcast path. Set the library path in each benchmark shell before starting Python.

```bash
nv="$PWD/.venv/lib/python3.12/site-packages/nvidia"
export LD_LIBRARY_PATH="$nv/cuda_runtime/lib:$nv/cublas/lib:$nv/cudnn/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export HF_HUB_OFFLINE=1
.venv/bin/python scripts/benchmark_transcription.py tmp/stage2/sample.wav cpu
.venv/bin/python scripts/benchmark_transcription.py tmp/stage2/sample.wav cuda
```

For device-wide memory sampling run `nvidia-smi --query-gpu=memory.used --format=csv -lms 50` in another WSL terminal and stop with Ctrl+C. RTF is inference seconds divided by audio seconds. Peak RSS measures process RAM.

## Transcribe a podcast

Install the optional transcription requirements from the benchmark section. The CLI uses local files only. Place the Small model in `models/small` or install the default Large-v3-turbo weights once in `models/turbo` using this WSL command.

```bash
(
  set -e
  mkdir -p models/turbo
  for file in config.json preprocessor_config.json tokenizer.json vocabulary.json model.bin; do
    curl -fL "https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/$file" -o "models/turbo/$file"
  done
  echo 'e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da  models/turbo/model.bin' | sha256sum -c -
)
```

From the project root in Ubuntu WSL, load your existing drive profile and the virtual environment's GPU libraries. Replace `episode.mp4` with an input filename or absolute path.

```bash
source .env.local
nv="$PWD/.venv/lib/python3.12/site-packages/nvidia"
export LD_LIBRARY_PATH="$nv/cuda_runtime/lib:$nv/cublas/lib:$nv/cudnn/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export HF_HUB_OFFLINE=1
mkdir -p tmp
.venv/bin/python main.py episode.mp4 --transcribe > tmp/episode.json
```

The shell replaces the redirected file on each run. Choose a fresh private destination and keep it separate from source media. Progress and fallback messages go to stderr. Standard output contains the JSON result with source name, video duration, stream index, model, actual device and precision, beam size, language, full text, segments and words. All times are source-relative seconds. Recognition output is preserved without timing repair. No speech can yield an empty segment list.

- `--model small` selects the lighter model. Set `AI_CLIPPER_MODEL_DIR` or `--model-dir` to change the parent of the two model directories.
- `--language en` specifies English. The default is automatic detection.
- `--device auto` tries CUDA FP16 and retries on CPU INT8 after a CUDA runtime or library error. Use `--device cuda` to require GPU execution or `--device cpu` to skip CUDA.
- Extraction uses a temporary 16 kHz mono WAV in the configured scratch directory. Allow about 115 MB per hour for this file. The job cleans it up on normal completion or exceptions.
- Without `--transcribe`, the existing clip generator remains available. Transcription runs separately from clip rendering and caches results by default.

## Transcript reuse

Source the ignored local profile in each shell. Set `AI_CLIPPER_TRANSCRIPT_DIR` to a dedicated private folder on the mounted drive, or use `--transcript-dir`. The default is the ignored `transcripts/` directory. Keep this folder outside served export directories.

Repeat the same `--transcribe` command to reuse a result. Look for “Reusing transcript” on stderr. The CLI still probes and hashes the entire source, so drive speed and recording size affect lookup time. A hit skips audio extraction and model loading. Clip count, length and layout do not affect reuse.

- `--refresh-transcript` runs recognition again and replaces the matching variant on success.
- `--no-cache` bypasses both reads and writes.
- Under each recording hash and settings hash, `transcript.json` holds the cache key, checksum and transcript. Standard output remains the plain transcript. `transcript.srt` uses the full recording's raw segment boundaries. Copy files elsewhere before editing. The cache regenerates altered SRT files and rebuilds damaged JSON.
- Variants persist until manually removed. Use a dedicated cache directory and review old variants with the app stopped. Keep original media separate.

## Short-form captions (Stage 5)

Use the same WSL profile and local model setup as transcription. For the 45 seconds starting one minute into the source, run

```bash
.venv/bin/python main.py episode.mp4 --captions --start 60 --duration 45
```

The command reuses the full-source transcript when available. It writes UTF-8 `captions.srt` and `captions.ass` together in a fresh batch in the configured export directory. Use these with the matching clip starting at zero. The full-recording cache SRT remains separate. No MP4 is generated in this mode.

Use seconds for both arguments. Defaults are start 0 and duration 30. A range outside the recording or with no recognized speech produces an error. ASS targets 1080 × 1920 with bold white DejaVu Sans, a black outline and a lower-centred position. Install the project requirements and ensure DejaVu Sans Bold is available to Pillow and libass. SRT appearance depends on the player.

## Export videos with subtitles (Stage 6)

Use the transcription setup above and FFmpeg with the libass `ass` filter. In the Ubuntu WSL project shell run

```bash
.venv/bin/python main.py episode.mp4 --subtitles --count 3 --duration 30 --layout pad
```

The CLI transcribes or reuses the recording once for the batch. Each MP4 has permanent captions and an editable UTF-8 SRT with the same base name. A speech-free interval yields an empty SRT and no visible text. The command prints MP4 paths. Choose `--layout crop` for centre cropping or omit `--subtitles` for the original MP4-only workflow. The Gradio interface offers the same option through **Generate subtitles**.

Editing the SRT cannot change pixels already encoded into the MP4. Disable automatic external subtitle loading in your player if text appears twice. Use `--captions` separately to export styled ASS and SRT for a specific interval.
