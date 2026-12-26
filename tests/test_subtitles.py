"""Check caption generation without inference or private recordings."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core.config import Storage
from core.pipeline import export_captions
from core.transcript import Segment, Transcript, Word
from editing.subtitles import Cue, generate_cues, to_ass, to_srt


def recording(*items):
    words = [Word(text, start, end, .9) for text, start, end in items]
    return Transcript("sample", 10, 1, "small", "cpu", "int8", 5, "en", 1, "",
                      [Segment(0, 10, "", words)])


class SubtitleTests(unittest.TestCase):
    def test_partial_words_and_exclusive_edges(self):
        track = recording(("before", 0, 1), ("hello", .9, 1.4), ("world", 1.4, 2.4),
                          ("after", 2, 3))
        self.assertEqual(generate_cues(track, 1, 1), [Cue(0, 100, "hello world")])

    def test_pauses_and_minimum_display(self):
        track = recording(("Hello", 0, .1), ("again", 1, 1.3))
        self.assertEqual(generate_cues(track, 0, 2),
                         [Cue(0, 60, "Hello"), Cue(100, 160, "again")])

    def test_punctuation_and_overlap(self):
        track = recording(("Fin", 0, .8), (".", .8, .9), ("Sí!", .85, 1.6))
        self.assertEqual(generate_cues(track, 0, 2),
                         [Cue(0, 85, "Fin."), Cue(85, 160, "Sí!")])

    def test_unicode_and_split_amount(self):
        track = recording(("Costó", 0, .2), ("$100", .2, .4), (",000", .4, .6))
        cues = generate_cues(track, 0, 2)
        for text in (to_srt(cues), to_ass(cues)):
            self.assertIn("Costó $100,000", text)

    def test_dense_speech_preserves_words_and_two_lines(self):
        words = "The biggest mistake people make is thinking that they need to be ready before they start".split()
        track = recording(*[(w, i*.18, (i+1)*.18) for i, w in enumerate(words)])
        cues = generate_cues(track, 0, 3)
        self.assertEqual(" ".join(c.text for c in cues).split(), words)
        self.assertTrue(all(0 <= c.start < c.end <= 300 and c.text.count("\n") <= 1
                            for c in cues))
        self.assertTrue(all(a.end <= b.start for a, b in zip(cues, cues[1:])))

    def test_empty_and_invalid_ranges(self):
        self.assertEqual(generate_cues(recording(), 1, 1), [])
        for start, duration in [(-1, 2), (0, 0), (9, 2), (float("nan"), 1)]:
            with self.assertRaises(ValueError):
                generate_cues(recording(), start, duration)

    def test_format_clocks_and_ass_linebreak(self):
        cues = [Cue(360123, 360200, "Café\n¡Hola!")]
        self.assertIn("01:00:01,230 --> 01:00:02,000", to_srt(cues))
        self.assertIn("1:00:01.23,1:00:02.00", to_ass(cues))
        self.assertIn(r"Café\N¡Hola!", to_ass(cues))

    def test_paired_export(self):
        with TemporaryDirectory() as root:
            storage = Storage(Path(root), Path(root), Path(root))
            srt, ass = export_captions(recording(("Test", 1, 2)), storage, 1, 2)
            self.assertEqual(srt.parent, ass.parent)
            self.assertIn("Test", srt.read_text())
            self.assertIn("Dialogue:", ass.read_text())

    def test_long_name_scales_down_in_ass(self):
        self.assertIn(r"{\fs", to_ass([Cue(0, 100, "W" * 40)]))

    def test_two_minute_offset_and_crossing_words(self):
        track = recording(("First", 119.9, 120.3), ("Hello", 121.4, 122.2),
                          ("World", 123.8, 124.6), ("Last", 128.2, 131))
        track = replace(track, duration=140)
        cues = generate_cues(track, 120, 10)
        self.assertEqual([cue.start for cue in cues], [0, 140, 380, 820])
        self.assertEqual(cues[-1].end, 1000)
