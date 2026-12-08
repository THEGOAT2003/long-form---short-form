# AI Clipper development instructions

- Build the local podcast workflow first. Add other niches only after the podcast engine is validated.
- Follow the milestones in [docs/ROADMAP.md](docs/ROADMAP.md). Update [docs/PROGRESS.md](docs/PROGRESS.md) when decisions or verification results change.
- Inspect existing files before editing, preserve working behavior, and run checks appropriate to each change. Use feature branches for significant implementations and write commit messages that describe each change.
- Keep shared media, transcription, rendering, and storage code independent of podcast selection logic. Introduce modules as their first callers need them.
- Use local inference and free tooling. Check Python, driver, runtime, and model compatibility before installing dependencies. Plan for 8 GB of VRAM and measure before overlapping GPU workloads. Use the Windows NVIDIA driver for WSL.
- Request approval before destructive operations, major architectural changes, significant system-wide installations, or a remote push. Confirm the external drive path before configuring permanent storage.
- Never automatically delete source video. Keep credentials, private data, virtual environments, models, and generated media out of Git.
- Explain important decisions and trade-offs briefly. Record which checks ran and any limitations.

## Development workflow

- After each milestone, report what changed, which files changed, checks and results, blockers or technical decisions, the next step, and whether user action is required.
- Continue through authorized work without waiting for routine decisions. If user intervention is required, provide the exact commands and terminal to use.
- Run the workflow through its normal entry points before recording a checkpoint. Keep significant changes on feature branches and use focused commits with descriptive messages.

## End-of-session routine

When the user indicates the development session is ending:

1. Run automated tests and record the results and any checks that could not run.
2. Update the relevant project documentation and `docs/PROGRESS.md` with achievements, technical decisions, limitations, run and storage notes, cleanup considerations, and a concrete next-session starting point.
3. Review the Git status, staged changes, and ignore rules for credentials, machine-specific paths, source media, exports, and temporary files.
4. Commit outstanding session changes with a descriptive message. Push the current branch when authorized, then verify the remote commit matches the local commit and the working tree is clean. Follow existing approval rules for pushes and destructive actions.
5. Summarize progress, tests, Git status, limitations, and the next milestone. Provide exact user-side steps for any blocked verification or authentication.
