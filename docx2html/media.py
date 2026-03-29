from __future__ import annotations

import base64
import mimetypes
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from .options import ConvertOptions
from .relationships import DocumentRelationships
from .result import ImageAsset


@dataclass(slots=True)
class ImageResolver:
    relationships: DocumentRelationships
    media_files: dict[str, bytes]
    options: ConvertOptions
    assets: list[ImageAsset] = field(default_factory=list)

    def resolve(self, rel_id: str, alt_text: str | None = None) -> tuple[str, str | None] | None:
        target = self.relationships.target_for(rel_id)
        if target is None:
            return None
        normalized_path = _normalize_word_target(target)
        data = self.media_files.get(normalized_path)
        if data is None:
            return None

        filename = PurePosixPath(normalized_path).name
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

        if self.options.image_mode == "callback" and self.options.image_handler is not None:
            src = self.options.image_handler(data, filename, content_type)
        else:
            payload = base64.b64encode(data).decode("ascii")
            src = f"data:{content_type};base64,{payload}"

        self.assets.append(
            ImageAsset(
                filename=filename,
                content_type=content_type,
                size_bytes=len(data),
                src=src,
            )
        )
        return src, alt_text


def _normalize_word_target(target: str) -> str:
    normalized = PurePosixPath("word") / PurePosixPath(target)
    return str(normalized)
