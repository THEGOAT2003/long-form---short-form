"""Source-relative recognition results. Times are seconds, as returned by Whisper."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Word:
    word: str
    start: float
    end: float
    probability: float


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    text: str
    words: list[Word]


@dataclass(frozen=True)
class Transcript:
    source: str
    duration: float
    audio_index: int
    model: str
    device: str
    compute_type: str
    beam_size: int
    language: str
    language_probability: float
    text: str
    segments: list[Segment]
