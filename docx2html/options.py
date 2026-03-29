from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(slots=True)
class ConvertOptions:
    image_mode: str = "inline"
    image_handler: Callable[[bytes, str, str], str] | None = None
