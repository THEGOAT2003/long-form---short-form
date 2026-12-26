"""Exercise selection and the CLI with a generated audiovisual source."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.config import Storage
from core.transcript import Segment, Transcript, Word
from core.pipeline import generate_clips
from editing.media import MediaError
from engines.podcast.selection import evenly_spaced_starts

PROJECT = Path(__file__).resolve().parents[1]


class SelectionTests(unittest.TestCase):
    def test_evenly_spaced_and_centered(self):
        self.assertEqual(evenly_spaced_starts(10, 2, 3), [0, 4, 8])
        self.assertEqual(evenly_spaced_starts(10, 2, 1), [4])
        self.assertEqual(evenly_spaced_starts(6, 2, 3), [0, 2, 4])

    def test_rejects_invalid_requests(self):
        for duration, count in [(0, 1), (float("nan"), 1), (2, 0), (3, 4)]:
            with self.subTest(duration=duration, count=count), self.assertRaises(ValueError):
                evenly_spaced_starts(10, duration, count)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools required")
class VideoTests(unittest.TestCase):
    def setUp(self):
        workspace = Path(self.enterContext(TemporaryDirectory()))
        self.storage = Storage(workspace / "inputs", workspace / "exports", workspace / "tmp")
        self.storage.input_dir.mkdir()
        self.source = self.storage.input_dir / "episode sample.mp4"
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=15",
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "6",
            "-c:v", "libx264", "-threads", "2", "-c:a", "aac", str(self.source),
        ], check=True)

    def test_cli_exports_both_layouts_with_audio(self):
        source_before = self.source.read_bytes()
        for layout in ("crop", "pad"):
            with self.subTest(layout=layout):
                result = subprocess.run([
                    sys.executable, "-B", str(PROJECT / "main.py"), self.source.name,
                    "--input-dir", str(self.storage.input_dir),
                    "--output-dir", str(self.storage.output_dir),
                    "--temp-dir", str(self.storage.temp_dir),
                    "--duration", "1.5", "--count", "2", "--layout", layout,
                ], check=True, capture_output=True, text=True)
                paths = [Path(line) for line in result.stdout.splitlines()]
                self.assertEqual(len(paths), 2)
                for path in paths:
                    self.assertTrue(path.is_relative_to(self.storage.output_dir))
                    probe = subprocess.check_output([
                        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json",
                        str(path),
                    ])
                    metadata = json.loads(probe)
                    video, audio = metadata["streams"]
                    self.assertEqual((video["width"], video["height"]), (1080, 1920))
                    self.assertEqual(video["sample_aspect_ratio"], "1:1")
                    self.assertEqual((video["codec_name"], audio["codec_name"]), ("h264", "aac"))
                    self.assertIn("mp4", metadata["format"]["format_name"].split(","))
                    self.assertAlmostEqual(float(metadata["format"]["duration"]), 1.5, delta=0.1)
                    subprocess.run([
                        "ffmpeg", "-v", "error", "-xerror", "-threads", "2",
                        "-i", str(path), "-f", "null", "-",
                    ], check=True)
        self.assertEqual(list(self.storage.temp_dir.iterdir()), [])
        self.assertEqual(len(list(self.storage.output_dir.iterdir())), 2)
        self.assertEqual(self.source.read_bytes(), source_before)

    def test_render_failure_cleans_partial_job(self):
        def fail_second_clip(source, destination, metadata, start, duration, layout):
            if start:
                raise MediaError("simulated render failure")
            destination.write_bytes(b"partial batch")

        with patch("core.pipeline.render_clip", side_effect=fail_second_clip):
            with self.assertRaisesRegex(MediaError, "simulated render failure"):
                generate_clips(self.source, self.storage, 2, 2, "crop")
        self.assertEqual(list(self.storage.temp_dir.iterdir()), [])
        self.assertEqual(list(self.storage.output_dir.iterdir()), [])
        self.assertTrue(self.source.is_file())

    def test_burn_in_matches_sidecar_after_seek_in_both_layouts(self):
        # A black picture makes the decoded caption pixels measurable.
        source = self.source.with_name("black screen.mp4")
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=320x180:r=10",
            "-i", str(self.source), "-t", "6", "-c:v", "libx264", "-c:a", "copy", str(source),
        ], check=True)
        original = source.read_bytes()
        # A single 2s clip from 6s starts at 2s.
        words = [Word(" Café", 2.5, 3.3, .98)]
        transcript = Transcript(source.name, 6, 1, "small", "cpu", "int8", 5, "fr", 1,
                                "Café", [Segment(2.5, 3.3, " Café", words)])
        for layout in ("crop", "pad"):
            with self.subTest(layout=layout):
                clip, = generate_clips(source, self.storage, 2, 1, layout, transcript=transcript)
                srt = clip.with_suffix(".srt")
                self.assertEqual(set(clip.parent.iterdir()), {clip, srt})
                self.assertEqual(srt.read_text(), "1\n00:00:00,500 --> 00:00:01,300\nCafé\n\n")
                raw = subprocess.check_output([
                    "ffmpeg", "-v", "error", "-i", str(clip), "-vf",
                    "crop=1080:300:0:1200,scale=216:60", "-pix_fmt", "gray",
                    "-f", "rawvideo", "-",
                ])
                size = 216 * 60
                visible = [i // size for i in range(0, len(raw), size)
                           if max(raw[i:i + size]) > 120]
                self.assertEqual(visible, list(range(5, 13)))
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual(list(self.storage.temp_dir.iterdir()), [])

    def test_captioned_batch_failure_leaves_no_partial_sidecars(self):
        word = Word(" Hello", 0, 1, .9)
        transcript = Transcript(self.source.name, 6, 1, "small", "cpu", "int8", 5,
                                "en", 1, "Hello", [Segment(0, 1, " Hello", [word])])
        with patch("core.pipeline.render_clip", side_effect=MediaError("failed")):
            with self.assertRaises(MediaError):
                generate_clips(self.source, self.storage, 2, 2, "pad", transcript=transcript)
        self.assertEqual(list(self.storage.temp_dir.iterdir()), [])
        self.assertEqual(list(self.storage.output_dir.iterdir()), [])
