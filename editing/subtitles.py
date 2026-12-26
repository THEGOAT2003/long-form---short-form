"""Phrase captions for a single source interval. Both formats share a 10 ms clock."""

from collections import Counter
import math
import re
from dataclasses import dataclass
from functools import lru_cache

from PIL import ImageFont

from core.transcript import Transcript

MAX_WORDS = 7
MIN_TICKS = 60
PAUSE = 0.45
WEAK_END = set("a an the to of in on for at with and or but is was i he she they we my your".split())


@dataclass(frozen=True)
class Cue:
    start: int  # centiseconds from clip start
    end: int
    text: str


@dataclass(frozen=True)
class Token:
    text: str
    start: float
    end: float


def _tokens(transcript: Transcript):
    pending = None
    for segment in transcript.segments:
        if not segment.words and segment.text.strip():
            raise ValueError("Captions require word timestamps.")
        for word in segment.words:
            text = " ".join(word.word.split())
            if not text:
                continue
            if pending and (re.fullmatch(r"[,.:;!?%…。，！？]+", text)
                            or (pending.text[-1].isdigit() and re.fullmatch(r"[,\.]\d+[%.,]?", text))
                            or (pending.text in ("$", "£", "€") and text[0].isdigit())):
                pending = Token(pending.text + text, pending.start, max(pending.end, word.end))
            else:
                if pending:
                    yield pending
                pending = Token(text, word.start, word.end)
    if pending:
        yield pending


def _boundary(word: str) -> float:
    if word.endswith((".", "!", "?", "。", "！", "？")):
        return -4
    if word.endswith((",", ";", ":", "，")):
        return -2
    return 3 if word.casefold() in WEAK_END else 0


def _break_cost(left: str, right: str) -> float:
    # Some recordings have no punctuation. Prefer clause starts and keep
    # English number phrases together when choosing between otherwise similar cuts.
    a, b = left.casefold(), right.casefold()
    if b in {"hundred", "thousand", "million", "billion", "dollars", "percent"}:
        return 8
    if b in {"that", "from", "to", "in", "on", "for"}:
        return -1.5
    if a.endswith("'s") or a in {"his", "her", "their", "so", "if", "because"}:
        return 4
    if a == b or b in {"and", "or", "but", "because", "so", "he", "she", "how", "if"}:
        return -3
    return _boundary(left)


def _phrases(words: list[Token]):
    """Minimize awkward breaks and short leftovers across the entire clip."""
    pairs = Counter((a.text, b.text) for a, b in zip(words, words[1:]))
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 68)

    @lru_cache(maxsize=2048)
    def width(text):
        return font.getlength(text)

    def wrap(parts):
        text = " ".join(parts)
        if width(text) <= 940 or len(parts) == 1:
            return text
        choices = []
        for k in range(1, len(parts)):
            a, b = " ".join(parts[:k]), " ".join(parts[k:])
            if max(width(a), width(b)) <= 940:
                cost = abs(width(a) - width(b)) / 120 + _break_cost(parts[k-1], parts[k])
                if len(parts) >= 4 and k in (1, len(parts)-1):
                    cost += 5
                choices.append((cost, a + "\n" + b))
        return min(choices)[1] if choices else None

    n = len(words)
    costs = [math.inf] * n + [0]
    choices = {}
    for i in reversed(range(n)):
        for j in range(i + 1, min(i + MAX_WORDS, n) + 1):
            last = words[j-1]
            span = last.end - words[i].start
            if j > i + 1 and (last.start - words[j-2].end >= PAUSE or span > 3.2):
                break
            text = wrap([w.text for w in words[i:j]])
            if text is None:
                break
            score = 4 + (j-i-5)**2 * .35 + max(0, .8-span) * 14
            if j < n:
                gap = max(0, words[j].start - last.end)
                score += _break_cost(last.text, words[j].text) - min(4, gap * 12)
                if pairs[last.text, words[j].text] > 1 and _boundary(last.text) == 0:
                    score += 2
                if words[j].end - words[j].start > .6:
                    score -= 2
            if score + costs[j] < costs[i]:
                costs[i] = score + costs[j]
                choices[i] = j, text
            if _boundary(last.text) == -4 and span >= .6:
                break
    i = 0
    while i < n:
        j, text = choices[i]
        yield words[i].start, max(w.end for w in words[i:j]), text
        i = j


def generate_cues(transcript: Transcript, start: float, duration: float) -> list[Cue]:
    if not math.isfinite(start + duration) or start < 0 or duration < .1 or start + duration > transcript.duration + 1e-6:
        raise ValueError("Caption range must fit the recording and last at least 0.1 seconds.")
    stop = start + duration
    words = [w for w in _tokens(transcript)
             if w.start < stop and (w.end > start or w.start == w.end == start)]
    limit = math.floor(duration * 100 + 1e-9)
    cues = []
    for left, right, text in _phrases(words):
        begin = min(limit - 1, max(0, round((left - start) * 100)))
        end = min(limit, round((right - start) * 100))
        if cues:
            prev = cues[-1]
            begin = max(begin, prev.start + 1)
            cues[-1] = Cue(prev.start, min(prev.end, begin), prev.text)
        if begin >= limit:
            continue
        cues.append(Cue(begin, min(limit, max(end, begin + MIN_TICKS)), text))
    # A final fragment can borrow empty time before it, without covering another cue.
    if cues:
        last = cues[-1]
        floor = cues[-2].end if len(cues) > 1 else 0
        cues[-1] = Cue(max(floor, min(last.start, last.end - MIN_TICKS)), last.end, last.text)
    return cues


def _time(ticks: int, ass: bool = False) -> str:
    minutes, rest = divmod(ticks, 6000)
    hours, minutes = divmod(minutes, 60)
    seconds, fraction = divmod(rest, 100)
    if ass:
        return f"{hours}:{minutes:02}:{seconds:02}.{fraction:02}"
    return f"{hours:02}:{minutes:02}:{seconds:02},{fraction:02}0"


def to_srt(cues: list[Cue]) -> str:
    return "".join(f"{i}\n{_time(c.start)} --> {_time(c.end)}\n{c.text}\n\n"
                   for i, c in enumerate(cues, 1))


STYLES = {"classic": "&H00FFFFFF", "yellow": "&H0000D7FF"}

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,DejaVu Sans,68,{colour},&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,5,0,2,80,80,480,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def to_ass(cues: list[Cue], style: str = "classic") -> str:
    if style not in STYLES:
        raise ValueError(f"Unknown subtitle style: {style}")
    lines = [HEADER.format(colour=STYLES[style])]
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 68)
    for cue in cues:
        text = cue.text.replace("\\", "\\\u2060").replace("{", r"\{").replace("}", r"\}")
        text = text.replace("\n", r"\N")
        # Fit an indivisible long name or URL without adding a third line.
        width = max(font.getlength(line) for line in cue.text.split("\n"))
        if width > 940:
            size = max(1, int(68 * 940 / width))
            text = r"{\fs" + str(size) + "}" + text
        lines.append(f"Dialogue: 0,{_time(cue.start, True)},{_time(cue.end, True)},Caption,,0,0,0,,{text}\n")
    return "".join(lines)
