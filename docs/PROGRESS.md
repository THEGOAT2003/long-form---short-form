# Project progress

## 2026-12-08

Phase 1 documentation and ignore rules are in place. The workspace inspection found an existing `.venv` and no application source tree.

| Check | Result |
| --- | --- |
| Linux shell and project path | Bash commands ran from the project root |
| OS | Ubuntu 24.04.5 LTS on WSL 2 |
| Python | `.venv/bin/python` runs Python 3.12.3 with the project virtual environment prefix |
| Virtual environment tools | pip 26.3, setuptools 84.2.1, wheel 0.48.0 |
| Git | 2.43.0. Git reports no repository and the visible `.git` directory is empty and read-only in this session |
| Media tools | FFmpeg and FFprobe both report `6.1.1-3ubuntu5` |
| NVIDIA | `nvidia-smi` started, but NVML reported that the operating system blocked GPU access |

GPU access, runtime library compatibility, and inference still need verification in a GPU-enabled WSL session. Use the Windows NVIDIA driver for WSL. [NVIDIA CUDA on WSL guide](https://docs.nvidia.com/cuda/wsl-user-guide/)

Ollama was unavailable on the session's PATH. The virtual environment has packaging tools. Faster-Whisper, Gradio, and Pytest can be introduced with their milestones. Verify the selected Python, CUDA, and cuDNN combination ahead of GPU inference. [Faster-Whisper GPU requirements](https://github.com/SYSTRAN/faster-whisper#gpu)

The external drive mount path and permanent storage configuration remain pending.

## Video processing proof of concept

The GitHub foundation is published. The proof of concept runs on CPU and has configurable local storage, FFprobe metadata extraction, evenly spaced clip selection, and a shared FFmpeg renderer behind CLI and Gradio entry points.

- Four automated tests passed on Python 3.12.3 and FFmpeg 6.1.1. Both layouts produced decodable 1080 × 1920 MP4s with H.264 and AAC from a generated audiovisual fixture.
- The CLI generated three center-cropped clips and Gradio generated three padded clips from the roughly 40-minute WikiTalks Podcast Episode 1. FFprobe measured each output within 0.1 s of the requested 10 s. The published source has no audio stream. The source is by IB COMPUTING and Wikimedians of Kerala User Group under CC BY-SA 4.0. [Source and license](https://commons.wikimedia.org/wiki/File:WikiTalks_Podcast_Episode_1.webm)
- A headless Chromium test uploaded a real 4-minute WikiCon interview through Gradio, generated two clips, and played a preview. FFprobe and FFmpeg decoding verified two padded 8-second clips with H.264, AAC, and 1080 × 1920 resolution. The interview is by .js and Flo Sorg (WikiTV) under CC BY-SA 3.0. [Source and license](https://commons.wikimedia.org/wiki/File:WikiCon_-_WikiTV-Interview_-_Rebecca_Cotton_WMDE.webm)

Test media and exports stay outside version control.

## External storage validation

Tested a user-supplied 305.6-second H.264/AAC podcast on a Windows drive mounted in WSL. The CLI exported three centre-cropped clips and Gradio exported three padded clips from the configured input directory. All six decoded successfully and FFprobe confirmed 1080 × 1920 H.264 video, AAC audio, and durations within 0.1 seconds of 30 seconds. The source checksum remained unchanged and render scratch directories were cleaned.

Gradio's cache copy failed to set timestamps on the Windows-mounted drive. Using a Linux-native preview cache fixed the request, and the downloaded previews matched the external exports byte for byte. Drive-specific paths are stored in the ignored local profile.

## Session closeout

The user manually inspected the clips and confirmed that video generation works. The chosen moments were not engaging. Selection spreads fixed-length clips across the timeline without interpreting the conversation. The CPU render path and both layouts are validated, including audio preservation on the user-supplied podcast. Test evidence covers a roughly 40-minute video and a 5-minute audiovisual sample. Multi-hour performance and GPU inference remain unverified.

- Re-ran the four automated tests and checked the installed Python dependencies. All passed. The suite covers selection, invalid requests, both export layouts, decoding, and cleanup after a failed render.
- Verified that representative original videos, generated clips, scratch and cache files, credentials, the virtual environment, and the machine-specific profile are ignored. The tracked file list contains project sources, docs, and configuration.
- Recorded the WSL mount and Gradio startup procedure in the README. Keep the preview cache on Linux and review the extra padded export batch and any leftover cache files manually.

### Next session

Start v0.2 with timestamped transcription. Use a short excerpt from the test podcast to verify Faster-Whisper and CTranslate2 compatibility in a GPU-enabled WSL terminal. Establish a CPU baseline and compare transcript accuracy and timestamp alignment. Once the transcript is reliable, use it for subtitle timing and as input to later content-based clip selection.

## 2026-12-26 — v0.2 Stage 1

Fast-forwarded GitHub main to the validated v0.1 commit `5dc71c7` and branched `feat/transcription-subtitles` from it. The original feature branch remains available. No application, dependency or test changes.

- All four regression tests passed via `.venv/bin/python -B -m unittest discover -s tests -v`, including CLI renders in both layouts, decoding, source preservation and failure cleanup.
- WSL 2, Python 3.12.3, Gradio 6.33.0 and FFmpeg/FFprobe 6.1.1. Pip reported no broken requirements. FFmpeg lists both subtitles and ASS filters.
- Normal WSL reported an NVIDIA GeForce RTX 4070 Laptop GPU with 8,188 MiB and Windows driver 610.78. The sandbox blocks NVML and presents the external drive as read-only. Use normal WSL for hardware and mount checks.
- E: was mounted read/write in WSL. The ignored profile's input, output, scratch and Linux preview cache directories passed permission checks. FFprobe read the 305.621-second H.264/AAC podcast. No external write test this session.
- Stage 2 starts with Python wheel, driver, CUDA runtime, cuBLAS and cuDNN compatibility checks before installation. WSL exposes libcuda. Faster-Whisper and CTranslate2 are absent from the virtual environment. GPU inference remains unverified. Compare CPU and GPU transcription sequentially on the same short excerpt, recording timing, accuracy, timestamp alignment and peak VRAM.

## 2026-12-26 — v0.2 Stage 2

Verified CPU and CUDA inference in normal WSL with multilingual small (model hash checked). Installed optional Python 3.12 wheels in .venv only. The driver was already available. CUDA runtime, cuBLAS and cuDNN were absent from the linker cache and are now loaded from the virtual environment as described in README. PyAV 19.1 rejected Faster-Whisper's metadata_errors argument despite passing dependency checks. PyAV 16.0.1 resolved it. Pip check and all four existing tests passed.

Sequential fresh processes on the same English sample (01:00–01:45, 16 kHz mono, beam 5, word timestamps, eight CPU threads). Results from scripts/benchmark_transcription.py follow.

| Device | Load | Inference | RTF | Peak RSS MiB | Device VRAM start → sampled peak MiB |
| --- | --- | --- | --- | --- | --- |
| CPU INT8/FP32 | 0.562 s | 5.934 s | 0.1319 | 754.3 | 1118 → 1257 |
| CUDA FP16 | 0.509 s | 1.861 s | 0.0413 | 892.4 | 1257 → 2209 |

VRAM includes other apps at 50 ms sampling. Initial diagnostic runs took 6.282 s CPU and 1.681 s GPU. Both detected English. SequenceMatcher aligned 144 normalized words (148 CPU, 147 GPU), 97.6% similarity after lowercasing and stripping non-alphanumeric characters. Median matched start difference was zero, 95th percentile 20 ms, maximum 360 ms. Seven FFmpeg silence ends (-35 dB, minimum 300 ms) were up to 503 ms from the nearest predicted onset. Pauses are approximate landmarks. No independent reference transcript or timed labels were available for absolute accuracy or word error rate.

Stage 3 should handle the zero-duration word at excerpt time 13.10 s on both devices, check phrase boundaries against speech and validate a full episode sample. Keep GPU jobs sequential pending longer tests. Private audio, diagnostic transcripts, logs and samples remain under ignored tmp/stage2 for local review. Model files remain in ignored models/small. Preserve original media.

## 2026-12-26 — v0.2 Stage 3

The user reviewed the Large-v3-turbo 45-second draft against the excerpt and found the wording accurate. This supersedes the earlier plan for automatic timestamp repair. Keep raw tokens, probabilities and timestamps, including zero-length values. Revisit quality checks if the user observes inaccuracies. This review covers the excerpt only.

Added shared audio extraction, local inference, structured transcripts and a standalone `main.py --transcribe` route. Default to turbo with automatic language and device selection. See README for the WSL library path and CLI invocation. No new dependencies. Nine unittest cases passed including the four rendering/selection regressions, selected audio track, missing audio, scratch cleanup, raw word preservation, missing weights and automatic versus explicit device handling. A real 45-second local video fixture with CUDA hidden and explicit English restarted on CPU Small INT8/FP32 and returned 13 segments.

Two full CLI runs per model on the same podcast (305.54 s video stream, 305.62 s container) with automatic English detection and CUDA FP16. First wall times were 20.37 s Small and 16.20 s turbo. Sequential repeat without other tests running follows. Times include extraction, loading and JSON output. Device-wide VRAM sampled every 100 ms includes other applications.

| Model | Wall time | Peak process RSS | VRAM start → peak | Segments |
| --- | --- | --- | --- | --- |
| Small | 22.18 s | 870 MiB | 1278 → 2572 MiB | 108 |
| Large-v3-turbo | 12.56 s | 1872 MiB | 1311 → 3814 MiB | 53 |

Verified original SHA-256 unchanged and parsed both JSON results. Private results and benchmark fixtures are under ignored tmp/stage3 for manual review. The CLI writes JSON to stdout and cleans up its own temporary WAV. No long-form performance claim. Next implement Stage 4 storage and reuse keyed by source, track, model and settings. Confirm any new permanent storage location first.

## 2026-12-26 — v0.2 Stage 4

Verified the configured E: mount, added the sibling transcripts directory to the ignored profile and retained models on WSL. Implemented file-based JSON reuse and a plain full-recording SRT per variant. Use the README transcription command with the profile loaded. Private CLI comparisons remain under ignored tmp/stage4. No automatic eviction.

The real Turbo CLI job took 18.62 s on a miss, 3.45 s on repeat and 0.26 s with different clip settings. Subsequent reuse including initial SRT creation took 8.66 s and a further hit 0.32 s. Output JSON matched byte for byte, FFprobe counted 63 SubRip packets and the original source checksum remained unchanged. Lookup still reads the full input, so large HDD files may be slower. All 16 tests passed, including variant invalidation, damaged records, failed replacement, changed input, cache controls and SRT regeneration.

Stage 5 starts with clip-relative cue grouping and readability using the saved transcript. Keep model times intact and defer timing correction until an issue is reported.

## 2026-12-26 — v0.2 Stage 5

Added paired clip-relative SRT and styled ASS export through --captions. Pinned the already installed Pillow 13.0.0 for DejaVu Sans Bold text measurement. Pip check and 25 unit/integration tests passed. No source or cached timing corrections.

The real CLI reused the external Turbo cache for 60–105 seconds. FFprobe read 30 packets in each format. Programmatic checks found 30 cues in the excerpt (shortest 640 ms) and 174 across the video (shortest 600 ms), all ordered, non-overlapping, within range and at most two lines. Verified the source checksum. Inspected sample libass frames for crop and pad. Private previews and exports are under ignored tmp/stage5. Centre cropping cut off part of the speaker in the sampled frame. The full-source transcript differs from the previously reviewed standalone excerpt, including words near cuts. Cue timing follows the model and has not been independently aligned by ear. Phrase scoring is English-oriented. Stage 6 should integrate optional burning into both render layouts and verify audio sync and readability in motion.

## 2026-12-26 — v0.2 Stage 6

Added optional CLI --subtitles rendering with matching editable SRT files. Omit the flag for plain MP4s. All 28 tests passed, including crossing words at 120 seconds, exact decoded caption visibility on frames 5–12 at 10 fps after seeking in both layouts, and failed batch cleanup.

Generated three real 30-second clips per layout on the configured drive using one cached Turbo transcript per job. All six decoded as 1080 × 1920 H.264/AAC, durations 30.00–30.03 seconds. Both sets of SRT files contained 16, 18 and 9 ordered cues inside the requested intervals. Audio cross-correlation of the first 29 seconds of each clip against its source interval peaked at zero lag at 8 kHz. Source SHA-256 unchanged. A final two-second CLI smoke export also decoded. Private paths, checks and stills remain in ignored tmp/stage6. Inspect exports manually before cleanup.

Sampled frames confirmed visible captions. Pad preserved the speaker while centre cropping cut him off. Word-level agreement with speech remains dependent on the model and has not been reviewed by ear. Next expose subtitle controls and MP4 previews through Gradio in Stage 7.

## 2026-12-26 — v0.2 Stage 7

The user approved Stage 6 playback and appearance. Added opt-in Gradio subtitles, language, model, device, reuse, Classic or Yellow and SRT controls. CLI and Gradio share validation, rendering and progress callbacks. Classic remains the default. Start Gradio with the profile and WSL GPU paths from README. The generate endpoint now returns gallery, files and log.

32 tests passed. Headless Chromium played a cached Turbo podcast preview, downloaded the SRT and switched back to plain mode with downloads cleared. The browser upload test played a preview from a two-clip interview batch. The CLI Small example transcribed on CUDA and produced three 1080 × 1920 H.264/AAC clips with SRT files. Verified yellow pixels and no separate SRT in a padded test. Python -S rendered a plain clip without third-party imports. Source checksum remained unchanged. Test artifacts are ignored under tmp/stage7 and the existing verification workspace. Stage 8 should exercise the complete UI on a longer recording, including a fresh transcription, resource usage and playback review.

## 2026-12-26 — v0.2 release checkpoint

The user imported a new podcast clip through Gradio and confirmed three subtitled exports worked as expected. The latest external batch contained three MP4/SRT pairs. FFmpeg decoded all MP4s and FFprobe confirmed 1080 × 1920 H.264/AAC at 30.03, 30.03 and 30.00 seconds. All 32 automated tests and pip check passed. Reviewed tracked files and ignore rules and added ASS to generated subtitle exclusions.

The CLI and Gradio support optional local transcription, cache reuse, caption styling and editable SRT exports. Use the README WSL profile and GPU library setup. Models stay on WSL. The mounted external drive holds recordings, transcripts, scratch and exports. Keep originals and review ignored test artifacts and export batches manually before cleanup.

No release blocker identified. Longer speech recordings, multi-hour throughput and sustained memory use remain unverified. Centre crop can miss speakers and clip selection remains evenly spaced. Next begin the v0.3 roadmap on a new feature branch from main. Ollama was absent from the WSL PATH and its loopback endpoint on port 11434 was unreachable. Check local runtime access first, then evaluate one cached transcript before integrating selection.
