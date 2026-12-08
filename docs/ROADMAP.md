# Roadmap

| Milestone | Deliverable | Validation |
| --- | --- | --- |
| Phase 1 | Environment checks, docs, Git baseline, and storage plan | Record tools and GPU access, verify ignore rules, and confirm storage location before configuring it |
| v0.1 | Extract a segment between manually supplied start and end timestamps | Check output duration and video and audio streams with FFprobe |
| v0.2 | Faster-Whisper transcription and synchronized subtitles | Run GPU inference on a small sample and inspect timestamp and subtitle alignment |
| v0.3 | Local LLM candidate selection and ranking | Check selected ranges against the transcript and source, then review clip quality |
| v0.4 | Gradio workflow for import, settings, preview, and export | Walk through the user workflow using a local video |
| v0.5 | Vertical 9:16 layouts with full-frame, center crop, and configurable split-screen options | Verify output dimensions and review representative framing |
| v1.0 | Podcast MVP with feedback, storage management, and robust error handling | Process a two-hour podcast and have a human reviewer assess five clips against the three-publishable-clips target |

## Remaining Phase 1 work

1. Review the local foundation checkpoint and publish it to the project repository after approval.
2. Run `nvidia-smi` in the normal Ubuntu WSL terminal and record the driver and GPU details. A reported CUDA UMD version describes driver capability. Runtime library compatibility and GPU inference require separate checks. [NVIDIA CUDA on WSL guide](https://docs.nvidia.com/cuda/wsl-user-guide/)
3. Confirm the external drive mount path and access before configuring permanent storage. Use a short local fixture for v0.1 so external storage and GPU inference do not delay segment extraction.
