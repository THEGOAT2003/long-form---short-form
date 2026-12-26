"""Offline checks for the CLI and Gradio controls."""

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import gradio as gr

from app.ui import generation_handler
from core.config import Storage
from core.pipeline import SubtitleOptions
from main import main


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        storage = Storage(Path("inputs"), Path("exports"), Path("tmp"))
        cls.generate = staticmethod(generation_handler(storage))

    @patch("app.ui.generate_clips")
    def test_ui_options_fallback_log_and_downloads(self, generate):
        def run(*args, progress, rendering, **kwargs):
            progress("Restarting on CPU.")
            rendering(1, 1)
            progress("Exported 1 clip")
            return [Path("clip-001.mp4")]

        generate.side_effect = run
        tracker = Mock()
        gallery, files, log = self.generate(None, "episode.mp4", 15, 1, "pad", True,
                                            "es", "small", "auto", False, "yellow", True,
                                            progress=tracker)
        self.assertEqual(generate.call_args.kwargs["subtitles"], SubtitleOptions(
            model="small", language="es", refresh=True, style="yellow"))
        self.assertEqual(gallery, [("clip-001.mp4", "clip-001")])
        self.assertEqual(files["value"], ["clip-001.srt"])
        self.assertIn("CPU", log)
        tracker.assert_any_call(1, desc="Complete")

    @patch("app.ui.generate_clips")
    def test_plain_ui_and_no_sidecars(self, generate):
        generate.return_value = [Path("clip.mp4")]
        for enabled in (False, True):
            _, files, _ = self.generate("upload.mp4", "", 15, 1, "crop", enabled,
                                        export_srt=False, progress=Mock())
            self.assertFalse(files["visible"])
            options = generate.call_args.kwargs["subtitles"]
            self.assertEqual(options, SubtitleOptions(export_srt=False) if enabled else None)

    @patch("app.ui.generate_clips")
    def test_source_and_inference_errors(self, generate):
        with self.assertRaises(gr.Error):
            self.generate("one.mp4", "two.mp4", 15, 1, "crop")
        generate.assert_not_called()
        generate.side_effect = RuntimeError("CUDA unavailable")
        with self.assertRaisesRegex(gr.Error, "CUDA unavailable"):
            self.generate(None, "one.mp4", 15, 1, "crop", True, progress=Mock())

    @patch("main.generate_clips", return_value=[])
    def test_cli_options(self, generate):
        with patch.object(sys, "argv", ["main.py", "episode.mp4", "--subtitles",
                                        "--subtitle-style", "yellow", "--model", "small",
                                        "--no-srt", "--language", "auto", "--device", "auto"]):
            main()
        self.assertEqual(generate.call_args.kwargs["subtitles"],
                         SubtitleOptions(model="small", export_srt=False, style="yellow"))
