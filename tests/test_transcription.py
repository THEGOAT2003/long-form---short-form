"""Offline regression tests with simulated inference and real FFmpeg audio."""

import shutil
import subprocess
import sys
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from analyzers.audio import extract_audio
from analyzers.transcription import transcribe_audio
from core.config import Storage
from core.pipeline import transcribe_video
from editing.media import probe_video


class InferenceTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        for name in ("config.json", "model.bin", "tokenizer.json"):
            (root / name).touch()
        self.progress = Mock()
        self.options = dict(source="sample.mp4", duration=3, audio_index=1,
                            model_dir=root, language="en", progress=self.progress)
        self.factory = Mock()
        self.enterContext(patch.dict(sys.modules, {
            "faster_whisper": SimpleNamespace(WhisperModel=self.factory),
        }))
        self.enterContext(patch("analyzers.transcription._check_cuda"))
        self.info = SimpleNamespace(language="en", language_probability=1.0)
        self.word = SimpleNamespace(word=" and", start=1.2, end=1.2, probability=.8)
        self.segment = SimpleNamespace(start=1, end=2, text=" and", words=[self.word])

    def test_auto_restarts_after_lazy_cuda_failure_and_keeps_raw_words(self):
        def broken():
            yield self.segment
            raise RuntimeError("CUDA out of memory")

        gpu, cpu = Mock(), Mock()
        self.factory.side_effect = [gpu, cpu]
        gpu.transcribe.return_value = broken(), self.info
        cpu.transcribe.return_value = iter([self.segment]), self.info
        cpu.model.device = "cpu"
        result = transcribe_audio(Path("audio.wav"), device="auto", **self.options)
        self.assertEqual(result.device, "cpu")
        self.assertEqual(result.text, "and")
        self.assertEqual(len(result.segments), 1)
        self.assertEqual(vars(result.segments[0].words[0]), vars(self.word))
        cpu.transcribe.assert_called_once_with(
            "audio.wav", language="en", beam_size=5, word_timestamps=True,
        )
        self.assertEqual([c.kwargs["device"] for c in self.factory.call_args_list],
                         ["cuda", "cpu"])
        self.assertTrue(all(c.kwargs["local_files_only"] for c in self.factory.call_args_list))

    def test_explicit_cuda_does_not_fall_back(self):
        self.factory.side_effect = RuntimeError("CUDA unavailable")
        with self.assertRaisesRegex(RuntimeError, "CUDA unavailable"):
            transcribe_audio(Path("audio.wav"), device="cuda", **self.options)
        self.factory.assert_called_once()

    def test_missing_model_never_downloads(self):
        self.options["model_dir"] /= "missing"
        with self.assertRaisesRegex(ValueError, "Missing local model"):
            transcribe_audio(Path("audio.wav"), device="cpu", **self.options)
        self.factory.assert_not_called()


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class AudioTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.storage = Storage(root, root / "out", root / "scratch")
        self.source = root / "sample media.mkv"

    def make_video(self, *args):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=64x64",
                        *args, "-t", "1", str(self.source)], check=True)

    def test_no_audio(self):
        self.make_video()
        with self.assertRaisesRegex(ValueError, "no audio"):
            transcribe_video(self.source, self.storage)
        self.assertFalse(self.storage.temp_dir.exists())

    def test_default_track_and_failure_cleanup(self):
        self.make_video("-f", "lavfi", "-i", "anullsrc", "-f", "lavfi", "-i", "sine",
                        "-map", "0", "-map", "1", "-map", "2", "-disposition:a:0", "0",
                        "-disposition:a:1", "default", "-c:a", "pcm_s16le")
        original = self.source.read_bytes()
        index = probe_video(self.source).audio_index
        self.assertEqual(index, 2)
        wav = self.source.with_suffix(".wav")
        extract_audio(self.source, index, wav)
        with wave.open(str(wav)) as audio:
            self.assertEqual((audio.getframerate(), audio.getnchannels()), (16000, 1))
            self.assertTrue(any(audio.readframes(8000)))
        with patch("core.pipeline.transcribe_audio", side_effect=RuntimeError("failed")) as run:
            with self.assertRaisesRegex(RuntimeError, "failed"):
                transcribe_video(Path(self.source.name), self.storage)
            self.assertEqual(run.call_args.kwargs["audio_index"], 2)
        self.assertEqual(list(self.storage.temp_dir.iterdir()), [])
        self.assertEqual(self.source.read_bytes(), original)
