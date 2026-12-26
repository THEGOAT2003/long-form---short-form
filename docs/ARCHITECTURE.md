# Architecture

Start with a modular Python monolith. Shared components can run in one local application while podcast-specific selection stays independent of media handling and rendering.

| Proposed module | Responsibility |
| --- | --- |
| `app/` | Gradio import, clip settings, preview, export, and feedback |
| `core/` | Pipeline coordination, configuration, and shared schemas |
| `engines/podcast/` | Podcast candidate generation, scoring, and selection |
| `analyzers/` | Shared audio and timestamped transcription via Faster-Whisper |
| `editing/` | FFmpeg extraction, layouts, rendering, and subtitles |
| `storage/` | Configurable paths, temporary artifacts, and SQLite persistence when needed |
| `intelligence/` | Future reference datasets and ranking experiments |
| `tests/` | Pytest coverage of behavior and media outputs |

Create modules as milestones need them. Add a root entry point, dependency manifest, and configuration example when they have concrete callers or settings.

## Video processing proof of concept

`main.py` and `app/ui.py` call the shared job in `core/pipeline.py`. The job reads source metadata and tracks via FFprobe, uses the podcast engine for timestamp selection, and passes each range to the FFmpeg renderer. The renderer produces square-pixel H.264 video in a 1080 × 1920 MP4 and transcodes the selected source audio track to AAC when present.

Each job renders into its own temporary directory. Finished clips are staged on the destination filesystem, then published together under a unique export directory. This prevents an ordinary failed render from exposing a partial export batch and supports separate temporary and export drives.

## Media and inference

Use source-relative timestamps across transcription, selection, and extraction. Validate ranges against source duration and translate subtitle cues to clip-relative time during rendering. FFprobe verifies input metadata and output streams and duration.

Use Faster-Whisper for transcription and Ollama for local language inference. CTranslate2 is the inference runtime behind Faster-Whisper. Verify Python 3.12 support and the chosen release's CUDA and cuDNN requirements before installing. Schedule GPU stages sequentially by default to fit the initial 8 GB VRAM target and measure peak memory before running them concurrently. [Faster-Whisper GPU requirements](https://github.com/SYSTRAN/faster-whisper#gpu)

## Storage

Keep code and Python dependencies on the native WSL filesystem. Make source, work, export, dataset, and model locations configurable when introduced. Plan to place large assets on the external HDD once its mount path is confirmed. Use application-owned temporary directories, clean up only artifacts owned by the application, and retain source files regardless of job outcome. Keep private databases, generated output, credentials, and model weights outside version control.

## Stage 3 implementation

The transcription CLI calls `core.pipeline.transcribe_video` independently of podcast selection. FFprobe chooses the same audio track as rendering. `analyzers/audio.py` prepares a job-scoped WAV with FFmpeg using the source timeline. `analyzers/transcription.py` loads a local model on demand and fully consumes the segment iterator before returning a `core/transcript.py` result. Automatic fallback restarts recognition from the beginning so partial GPU results cannot be duplicated. CLI progress uses stderr and the JSON result uses stdout. Model tokens and times remain unchanged. Stage 4 adds persistence around this job.

## Stage 4 transcript cache

After probing, the shared job keys a variant by source SHA-256, audio index, model name and file metadata (inode, size and nanosecond mtime), requested language and device, beam size, word timestamps, inference package versions and format/pipeline revisions. Bump the pipeline revision when extraction or decoding defaults change. Replace a model with identical metadata only with a forced refresh. Automatic device selection can reuse an earlier CPU fallback. Request CUDA explicitly to isolate GPU results.

The JSON record is authoritative. Each file is replaced atomically within its own directory. A missing or stale derived SRT is rebuilt on reuse. Input signatures are rechecked before JSON publication. Simultaneous misses may duplicate work. No database or eviction process is required.

## Stage 5 caption generation

`editing/subtitles.py` groups overlapping source words for one interval, joining attached punctuation and split amounts before clipping. It scores alternative phrase breaks using punctuation, pauses, measured font width, short fragments and English word patterns. Up to seven tokens and two explicit lines per cue. The target minimum is 600 ms where adjacent speech and the clip boundary allow. Both serializers share integer centiseconds to prevent rounding disagreements. Only display timings are adjusted. The cached transcription stays intact.

## Stage 6 video export

The opt-in CLI passes one transcript to the shared clip job. Each selected interval generates one cue list for both the editable SRT and temporary ASS. Input seeking supplies the clip-relative video clock. FFmpeg applies libass after scaling and framing, using a private scratch working directory to keep paths out of filter syntax. Only MP4 and SRT files are staged for atomic batch publication. Plain jobs skip transcription and caption filters.

## Stage 7 interface

CLI and Gradio supply the same optional SubtitleOptions to generate_clips. Clip ranges are validated before transcript lookup. The plain path skips inference and subtitle imports. The UI queues one generation job at a time, reports transcription stages and rendering counts, and returns a gallery, optional SRT downloads and a job log. Gradio API clients using the generate endpoint should expect these three outputs.
