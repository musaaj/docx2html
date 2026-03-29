from __future__ import annotations

from pathlib import Path
from typing import Union

from .convert.pipeline import convert_source
from .options import ConvertOptions
from .result import ConvertResult

SourceType = Union[str, Path, bytes, bytearray]


def convert_docx(source: SourceType, options: ConvertOptions | None = None) -> ConvertResult:
    return convert_source(source=source, options=options or ConvertOptions())
