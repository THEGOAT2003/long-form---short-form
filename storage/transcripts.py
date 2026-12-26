"""Private, versioned transcript cache. One atomic JSON file per variant."""

import hashlib
import json
import os
from dataclasses import asdict, dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from contextlib import contextmanager
from tempfile import NamedTemporaryFile

from core.transcript import Segment, Transcript, Word

FORMAT_VERSION = 1
# Bump for changes to extraction or decoding defaults not identified below.
PIPELINE_VERSION = 1


def _digest(value: dict) -> str:
    data = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def _version(package: str) -> str | None:
    try:
        return version(package)
    except PackageNotFoundError:
        return None


def _signature(path: Path) -> tuple[int, int, int]:
    stat = path.stat()
    return stat.st_ino, stat.st_size, stat.st_mtime_ns


def _model_files(directory: Path) -> dict:
    return {p.name: list(_signature(p)) for p in directory.glob("*")
            if p.suffix in {".json", ".txt", ".bin"} and p.is_file()}


def _srt_time(seconds: float) -> str:
    minutes, millis = divmod(round(seconds * 1000), 60000)
    hours, minutes = divmod(minutes, 60)
    seconds, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def _srt(result: Transcript) -> str:
    return "".join(
        f"{i}\n{_srt_time(s.start)} --> {_srt_time(s.end)}\n{s.text.strip()}\n\n"
        for i, s in enumerate(result.segments, 1)
    )


@contextmanager
def _atomic_writer(path: Path):
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                              prefix=".partial-", delete=False)
    try:
        with temp:
            yield temp
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


@dataclass(frozen=True)
class CacheEntry:
    path: Path
    key: dict
    source: Path
    signature: tuple[int, int, int]
    model_dir: Path

    @classmethod
    def identify(cls, root: Path, source: Path, *, audio_index: int, model_dir: Path,
                 language: str | None, device: str, beam_size: int):
        signature = _signature(source)
        with source.open("rb") as stream:
            source_id = hashlib.file_digest(stream, "sha256").hexdigest()
        key = dict(
            format_version=FORMAT_VERSION, pipeline_version=PIPELINE_VERSION,
            source_sha256=source_id, audio_index=audio_index, model=model_dir.name,
            model_files=_model_files(model_dir), language=language, device=device,
            beam_size=beam_size, word_timestamps=True,
            faster_whisper=_version("faster-whisper"), ctranslate2=_version("ctranslate2"),
        )
        path = root / source_id / _digest(key) / "transcript.json"
        return cls(path, key, source, signature, model_dir)

    def check_inputs(self) -> None:
        if (_signature(self.source) != self.signature
                or _model_files(self.model_dir) != self.key["model_files"]):
            raise RuntimeError("Source or model changed during transcription. Retry the job.")

    def load(self) -> Transcript | None:
        try:
            record = json.loads(self.path.read_text(encoding="utf-8"))
            data = record["transcript"]
            if record["key"] != self.key or record["checksum"] != _digest(data):
                return None
            segments = []
            for item in data.pop("segments"):
                words = [Word(**word) for word in item.pop("words")]
                segments.append(Segment(**item, words=words))
            data["source"] = self.source.name
            result = Transcript(**data, segments=segments)
        except (FileNotFoundError, ValueError, TypeError, KeyError, AttributeError):
            return None
        self.check_inputs()
        self.write_sidecar(result)
        return result

    def write_sidecar(self, result: Transcript) -> None:
        # JSON is authoritative. Recreate missing or stale derived text on reuse.
        path = self.path.with_suffix(".srt")
        content = _srt(result)
        if path.is_file() and path.read_bytes() == content.encode("utf-8"):
            return
        if path.resolve() == self.source:
            raise ValueError("Cache path conflicts with the source")
        with _atomic_writer(path) as output:
            output.write(content)

    def save(self, result: Transcript) -> None:
        data = asdict(result)
        record = dict(key=self.key, checksum=_digest(data), transcript=data)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.resolve() == self.source:
            raise ValueError("Cache path conflicts with the source")
        with _atomic_writer(self.path) as output:
            json.dump(record, output, ensure_ascii=False, allow_nan=False)
            self.check_inputs()
        self.write_sidecar(result)
