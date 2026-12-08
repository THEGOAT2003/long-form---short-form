"""Local Gradio interface over the shared podcast clip pipeline."""

import os
from pathlib import Path

import gradio as gr

from core.config import Storage
from core.pipeline import generate_clips
from editing.media import MediaError


def build_app(storage: Storage) -> gr.Blocks:
    def generate(upload: str | None, local_path: str, duration: float, count: int, layout: str):
        path = local_path.strip()
        if bool(upload) == bool(path):
            raise gr.Error("Choose one source: upload a video or enter a local video path.")
        if count is None or count < 1:
            raise gr.Error("Clip count must be at least one.")
        if duration is None:
            raise gr.Error("Enter the clip duration in seconds.")

        try:
            clips = generate_clips(Path(path or upload), storage, duration, count, layout)
        except (MediaError, OSError, ValueError) as error:
            raise gr.Error(str(error)) from error
        return [(str(clip), clip.stem) for clip in clips]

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
        generate_button = gr.Button("Generate clips", variant="primary")
        previews = gr.Gallery(label="Generated clips", columns=3, object_fit="contain")
        generate_button.click(
            generate, [upload, local_path, duration, count, layout], previews, api_name="generate",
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
