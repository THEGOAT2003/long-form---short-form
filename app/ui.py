"""Local Gradio interface over the shared podcast clip pipeline."""

import os
from pathlib import Path

import gradio as gr

from core.config import Storage
from core.pipeline import SubtitleOptions, generate_clips
from editing.media import MediaError


def generation_handler(storage: Storage):
    def generate(upload, local_path, duration, count, layout, enabled=False, language="auto",
                 model="turbo", device="auto", reuse=True, style="classic", export_srt=True,
                 progress=gr.Progress()):
        path = (local_path or "").strip()
        if bool(upload) == bool(path):
            raise gr.Error("Choose one source: upload a video or enter a local video path.")
        if count is None or count < 1:
            raise gr.Error("Clip count must be at least one.")
        if duration is None:
            raise gr.Error("Enter the clip duration in seconds.")

        options = None
        if enabled:
            options = SubtitleOptions(
                model=model, device=device, language=None if language == "auto" else language,
                refresh=not reuse, style=style, export_srt=export_srt,
            )
        messages = []

        def report(message):
            if message.startswith(("Reusing transcript from ", "Saved transcript to ")):
                message = "Reusing saved transcript" if message.startswith("Reusing") else "Saved transcript"
            messages.append(message)
            progress((0, None), desc=message)

        def rendering(index, total):
            message = f"Rendering clip {index} of {total}"
            messages.append(message)
            progress((index - 1, total), desc=message, unit="clips")

        try:
            progress(0, desc="Checking recording")
            clips = generate_clips(
                Path(path or upload), storage, duration, count, layout,
                subtitles=options, progress=report, rendering=rendering,
            )
        except (MediaError, RuntimeError, OSError, ValueError) as error:
            raise gr.Error(str(error)) from error
        progress(1, desc="Complete")
        files = [str(clip.with_suffix(".srt")) for clip in clips] if enabled and export_srt else []
        return ([(str(clip), clip.stem) for clip in clips],
                gr.update(value=files or None, visible=bool(files)),
                "\n".join(messages))

    return generate


def build_app(storage: Storage) -> gr.Blocks:
    with gr.Blocks(title="AI Clipper", analytics_enabled=False, delete_cache=(3600, 86400)) as app:
        gr.Markdown("# AI Clipper")
        upload = gr.File(label="Upload a podcast video", type="filepath", file_types=["video"])
        local_path = gr.Textbox(
            label="Or enter a local video path",
            placeholder="episode.mp4",
            info="Use an absolute path or a filename in the configured input directory.",
        )
        with gr.Row():
            duration = gr.Number(label="Clip duration (seconds)", value=30, minimum=0.1)
            count = gr.Number(label="Number of clips", value=3, minimum=1, precision=0)
            layout = gr.Radio(
                [("Centre crop", "crop"), ("Full-frame padding", "pad")],
                label="Vertical layout", value="crop",
            )
        enabled = gr.Checkbox(label="Generate subtitles", value=False)
        with gr.Column(visible=False) as settings:
            gr.Markdown("### Transcription")
            with gr.Row():
                language = gr.Dropdown(
                    [("Auto-detect", "auto"), ("English", "en"), ("Spanish", "es"),
                     ("French", "fr"), ("German", "de"), ("Italian", "it"), ("Portuguese", "pt")],
                    label="Language", value="auto", allow_custom_value=True,
                    info="Choose a language or enter a Whisper language code.",
                )
                model = gr.Dropdown([("Large-v3-turbo", "turbo"), ("Small", "small")],
                                    label="Model", value="turbo")
                device = gr.Dropdown([("Auto", "auto"), ("GPU (CUDA)", "cuda"), ("CPU", "cpu")],
                                     label="Processing", value="auto")
            reuse = gr.Checkbox(label="Reuse saved transcript", value=True,
                                info="Turn off to transcribe again and replace this saved version.")
            gr.Markdown("### Subtitle settings")
            with gr.Row():
                style = gr.Dropdown([("Classic", "classic"), ("Yellow", "yellow")],
                                    value="classic", label="Style")
                export_srt = gr.Checkbox(label="Export SRT files", value=True,
                                         info="Captions stay visible in the MP4 either way.")
        enabled.change(lambda value: gr.update(visible=value), enabled, settings,
                       queue=False, api_name=False)
        generate_button = gr.Button("Generate clips", variant="primary")
        previews = gr.Gallery(label="Generated clips", columns=3, object_fit="contain")
        downloads = gr.File(label="Subtitle files", file_count="multiple",
                            interactive=False, visible=False)
        status = gr.Textbox(label="Processing log", interactive=False, max_lines=6)
        generate_button.click(
            generation_handler(storage), [upload, local_path, duration, count, layout, enabled, language,
                       model, device, reuse, style, export_srt],
            [previews, downloads, status], api_name="generate", concurrency_limit=1,
            show_progress_on=[previews],
        )
    return app


def main() -> None:
    storage = Storage.from_environment()
    os.environ.setdefault("GRADIO_TEMP_DIR", str(storage.temp_dir.resolve() / "gradio"))
    build_app(storage).launch(
        server_name="127.0.0.1", share=False, allowed_paths=[str(storage.output_dir.resolve())],
    )


if __name__ == "__main__":
    main()
