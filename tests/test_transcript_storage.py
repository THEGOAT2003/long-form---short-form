"""Exercise the cache through the shared job without models or external media."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.config import Storage
from core.pipeline import transcribe_video
from core.transcript import Segment, Transcript, Word
from editing.media import VideoMetadata


class TranscriptStorageTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.storage = Storage(root, root / "out", root / "tmp", root / "models", root / "cache")
        self.source = root / "episode.mp4"
        self.source.write_bytes(b"recording")
        self.probe = self.enterContext(patch("core.pipeline.probe_video"))
        self.probe.return_value = VideoMetadata(1, 100, 100, 0, 1)
        self.extract = self.enterContext(patch("core.pipeline.extract_audio"))
        self.infer = self.enterContext(patch("core.pipeline.transcribe_audio"))
        self.result = Transcript(
            self.source.name, 1, 1, "turbo", "cuda", "float16", 5, "es", .98, "Sí",
            [Segment(0, 1, " Sí", [Word(" Sí", .2, .2, .9)])],
        )
        self.infer.return_value = self.result

    def job(self, **kwargs):
        return transcribe_video(self.source, self.storage, **kwargs)

    def test_round_trip_skips_extraction_even_after_rename(self):
        self.job()
        self.assertEqual(self.job(), self.result)
        self.source = self.source.rename(self.source.with_name("copy.mp4"))
        self.assertEqual(self.job().source, "copy.mp4")
        self.extract.assert_called_once()
        self.infer.assert_called_once()

    def test_distinct_variants_coexist(self):
        self.job()
        self.job(language="es")
        self.job(model="small")
        self.job(device="cpu")
        self.job()
        self.assertEqual(self.infer.call_count, 4)
        self.probe.return_value = VideoMetadata(1, 100, 100, 0, 2)
        self.job()
        self.source.write_bytes(b"different")
        self.job()
        with patch("storage.transcripts.FORMAT_VERSION", 2):
            self.job()
        with patch("core.pipeline.BEAM_SIZE", 1):
            self.job()
        model_dir = self.storage.model_dir / "turbo"
        model_dir.mkdir(parents=True)
        (model_dir / "model.bin").write_bytes(b"new")
        self.job()
        self.assertEqual(self.infer.call_count, 9)

    def test_bypass_and_refresh(self):
        self.job(cache=False)
        self.assertFalse(self.storage.transcript_dir.exists())
        self.job()
        self.job(cache=False)
        self.job(refresh=True)
        self.job()
        self.assertEqual(self.infer.call_count, 4)

    def test_damaged_entries_rebuilt(self):
        self.job()
        path = next(self.storage.transcript_dir.rglob("transcript.json"))
        for bad in ("{", "null", "{}"):
            path.write_text(bad)
            self.job()
        record = json.loads(path.read_text())
        record["transcript"]["text"] = "bad"
        path.write_text(json.dumps(record))
        self.assertEqual(self.job(), self.result)
        self.assertEqual(self.infer.call_count, 5)

    def test_failed_replace_preserves_previous_entry(self):
        self.job()
        with patch("storage.transcripts.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.job(refresh=True)
        self.assertEqual(self.job(), self.result)
        self.assertEqual(self.infer.call_count, 2)
        self.assertFalse(list(self.storage.transcript_dir.rglob(".partial-*")))

    def test_changed_source_is_not_cached(self):
        def change(*args, **kwargs):
            self.source.write_bytes(b"changed while reading")
            return self.result
        self.infer.side_effect = change
        with self.assertRaisesRegex(RuntimeError, "changed"):
            self.job()
        self.assertFalse(list(self.storage.transcript_dir.rglob("transcript.json")))

    def test_srt_uses_segments_and_recovers_without_inference(self):
        self.job()
        path = next(self.storage.transcript_dir.rglob("transcript.srt"))
        expected = "1\n00:00:00,000 --> 00:00:01,000\nSí\n\n"
        self.assertEqual(path.read_text(), expected)
        path.write_text("stale")
        self.job()
        self.assertEqual(path.read_text(), expected)
        self.infer.assert_called_once()
