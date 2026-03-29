from __future__ import annotations

from pathlib import Path

from ..media import ImageResolver
from ..math_settings import parse_math_settings
from ..numbering import parse_numbering
from ..options import ConvertOptions
from ..parse.document import parse_document
from ..render.html import render_document
from ..relationships import parse_document_relationships
from ..result import ConvertResult
from ..warnings import FOOTERS_IGNORED, HEADERS_IGNORED
from ..zip_reader import read_docx


def convert_source(source: str | Path | bytes | bytearray, options: ConvertOptions) -> ConvertResult:
    archive = read_docx(source)
    warning_set: set[str] = set()

    if any(name.startswith("word/header") and name.endswith(".xml") for name in archive.file_names):
        warning_set.add(HEADERS_IGNORED)
    if any(name.startswith("word/footer") and name.endswith(".xml") for name in archive.file_names):
        warning_set.add(FOOTERS_IGNORED)

    numbering = parse_numbering(archive.numbering_tree)
    math_settings = parse_math_settings(archive.settings_tree)
    relationships = parse_document_relationships(archive.document_relationships_tree)
    image_resolver = ImageResolver(
        relationships=relationships,
        media_files=archive.media_files,
        options=options,
    )
    document = parse_document(archive.document_tree, warning_set, numbering, image_resolver, math_settings)
    html = render_document(document)

    return ConvertResult(
        html=html,
        assets=image_resolver.assets,
        warnings=sorted(warning_set),
        meta={
            "has_math": "<math-span" in html or "<math-div" in html,
            "has_images": "<img " in html,
            "has_shapes": "<svg " in html,
            "unsupported_features": sorted(warning_set),
        },
    )
