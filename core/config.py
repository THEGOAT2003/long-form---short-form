"""Storage and render settings shared by the CLI and interface."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Storage:
    input_dir: Path
    output_dir: Path
    temp_dir: Path
    model_dir: Path = Path("models")
    transcript_dir: Path = Path("transcripts")

    @classmethod
    def from_environment(cls) -> "Storage":
        return cls(
            Path(os.environ.get("AI_CLIPPER_INPUT_DIR", "inputs")).expanduser(),
            Path(os.environ.get("AI_CLIPPER_OUTPUT_DIR", "exports")).expanduser(),
            Path(os.environ.get("AI_CLIPPER_TEMP_DIR", "tmp")).expanduser(),
            Path(os.environ.get("AI_CLIPPER_MODEL_DIR", "models")).expanduser(),
            Path(os.environ.get("AI_CLIPPER_TRANSCRIPT_DIR", "transcripts")).expanduser(),
        )

    def resolve_source(self, source: Path) -> Path:
        source = source.expanduser()
        return (self.input_dir / source).resolve()
