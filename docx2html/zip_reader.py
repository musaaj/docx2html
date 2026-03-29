from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from lxml import etree

from .errors import InvalidDocxError


@dataclass(slots=True)
class DocxArchive:
    file_names: set[str]
    document_tree: etree._Element
    numbering_tree: etree._Element | None
    settings_tree: etree._Element | None
    document_relationships_tree: etree._Element | None
    media_files: dict[str, bytes]


def read_docx(source: str | Path | bytes | bytearray) -> DocxArchive:
    try:
        if isinstance(source, (bytes, bytearray)):
            return _read_docx_from_bytes(bytes(source))
        return _read_docx_from_path(Path(source))
    except BadZipFile as exc:
        raise InvalidDocxError("Source is not a valid DOCX zip archive") from exc


def _read_docx_from_path(path: Path) -> DocxArchive:
    with path.open("rb") as handle:
        return _read_docx_from_bytes(handle.read())


def _read_docx_from_bytes(data: bytes) -> DocxArchive:
    from io import BytesIO

    with ZipFile(BytesIO(data)) as archive:
        file_names = set(archive.namelist())
        if "word/document.xml" not in file_names:
            raise InvalidDocxError("DOCX archive is missing word/document.xml")
        document_bytes = archive.read("word/document.xml")
        numbering_bytes = archive.read("word/numbering.xml") if "word/numbering.xml" in file_names else None
        settings_bytes = archive.read("word/settings.xml") if "word/settings.xml" in file_names else None
        document_relationships_bytes = archive.read("word/_rels/document.xml.rels") if "word/_rels/document.xml.rels" in file_names else None
        media_files = {
            name: archive.read(name)
            for name in file_names
            if name.startswith("word/media/")
        }

    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    document_tree = etree.fromstring(document_bytes, parser=parser)
    numbering_tree = etree.fromstring(numbering_bytes, parser=parser) if numbering_bytes is not None else None
    settings_tree = etree.fromstring(settings_bytes, parser=parser) if settings_bytes is not None else None
    document_relationships_tree = (
        etree.fromstring(document_relationships_bytes, parser=parser)
        if document_relationships_bytes is not None
        else None
    )
    return DocxArchive(
        file_names=file_names,
        document_tree=document_tree,
        numbering_tree=numbering_tree,
        settings_tree=settings_tree,
        document_relationships_tree=document_relationships_tree,
        media_files=media_files,
    )
