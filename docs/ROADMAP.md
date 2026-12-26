# Roadmap

| Milestone | Deliverable | Validation |
| --- | --- | --- |
| Phase 1 | Environment checks, docs, Git baseline, and storage plan | Record tools and GPU access, verify ignore rules, and confirm storage location before configuring it |
| v0.1 proof of concept | CLI and local Gradio workflow for evenly spaced vertical clips with crop and padding | Check output duration and audiovisual streams with FFprobe and preview clips in Gradio |
| v0.2 | Faster-Whisper transcription and synchronized subtitles | Run GPU inference on a small sample and inspect timestamp and subtitle alignment |
| v0.3 | Local LLM candidate selection and ranking | Check selected ranges against the transcript and source, then review clip quality |
| v0.4 | Gradio workflow for import, settings, preview, and export | Walk through the user workflow using a local video |
| v0.5 | Vertical 9:16 layouts with full-frame, center crop, and configurable split-screen options | Verify output dimensions and review representative framing |
| v1.0 | Podcast MVP with feedback, storage management, and robust error handling | Process a two-hour podcast and have a human reviewer assess five clips against the three-publishable-clips target |

## Phase 1 verification

1. Foundation checkpoint published to GitHub.
2. WSL detected the RTX 4070 Laptop GPU and driver 610.78 on 2026-12-26. Stage 2 verified CUDA inference and a CPU baseline.
3. External input, export and render scratch directories were configured and validated on a mounted WSL drive. The proof of concept uses CPU rendering.

## v0.3 — Podcast candidate selection and ranking

Proposed sequence after the v0.2 transcription and subtitle release

1. Verify local Ollama access from WSL. Benchmark a small instruction model using a cached transcript. Measure latency and peak memory with sequential GPU workloads.
2. Build transcript windows with stable word or segment IDs and enough context across boundaries. Keep the original timestamps.
3. Generate candidates with a hook, complete thought and payoff. Ask for structured IDs and a short reason. Resolve IDs against the transcript and reject invalid ranges.
4. Refine starts and endings around speech and pauses. Respect requested duration and source bounds. Avoid cutting a sentence just to fill the target.
5. Rank for clarity, interest and standalone value. Remove overlapping ranges and repetitive ideas. Surface a shortfall if too few valid candidates remain.
6. Offer intelligent and evenly spaced selection in CLI and Gradio. Reuse the renderer, optional subtitles and cache. Show candidate reasons for review.
7. Compare both modes on the same recordings with identical count and duration settings. Record human preferences, boundary issues, latency and resource use. Keep the two-hour, three-of-five publishability target for v1.0.
