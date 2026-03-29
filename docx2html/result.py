from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ImageAsset:
    filename: str
    content_type: str
    size_bytes: int
    src: str


@dataclass(slots=True)
class ConvertResult:
    html: str
    assets: list[Any] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)
