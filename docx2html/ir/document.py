from __future__ import annotations

from dataclasses import dataclass, field

from .blocks import Block


@dataclass(slots=True)
class Document:
    blocks: list[Block] = field(default_factory=list)
