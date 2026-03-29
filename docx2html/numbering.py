from __future__ import annotations

from dataclasses import dataclass, field

from lxml import etree


NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}


@dataclass(slots=True)
class NumberingDefinitions:
    abstract_levels: dict[str, dict[int, str]] = field(default_factory=dict)
    num_to_abstract: dict[str, str] = field(default_factory=dict)

    def list_format_for(self, num_id: str, level: int) -> str | None:
        abstract_id = self.num_to_abstract.get(num_id)
        if abstract_id is None:
            return None
        return self.abstract_levels.get(abstract_id, {}).get(level)

    def list_kind_for(self, num_id: str, level: int) -> str | None:
        num_format = self.list_format_for(num_id, level)
        if num_format is None:
            return None
        if num_format == "bullet":
            return "ul"
        return "ol"

    def list_style_for(self, num_id: str, level: int) -> str | None:
        num_format = self.list_format_for(num_id, level)
        if num_format is None:
            return None
        return _html_list_style(num_format)


def parse_numbering(root: etree._Element | None) -> NumberingDefinitions:
    if root is None:
        return NumberingDefinitions()

    abstract_levels: dict[str, dict[int, str]] = {}
    num_to_abstract: dict[str, str] = {}

    for abstract_num in root.findall("w:abstractNum", namespaces=NS):
        abstract_id = abstract_num.get(_qname("w", "abstractNumId"))
        if abstract_id is None:
            continue
        levels: dict[int, str] = {}
        for level in abstract_num.findall("w:lvl", namespaces=NS):
            level_id = level.get(_qname("w", "ilvl"))
            num_format = level.find("w:numFmt", namespaces=NS)
            if level_id is None or num_format is None:
                continue
            value = num_format.get(_qname("w", "val"))
            if value is None:
                continue
            try:
                levels[int(level_id)] = value
            except ValueError:
                continue
        abstract_levels[abstract_id] = levels

    for num in root.findall("w:num", namespaces=NS):
        num_id = num.get(_qname("w", "numId"))
        abstract_ref = num.find("w:abstractNumId", namespaces=NS)
        if num_id is None or abstract_ref is None:
            continue
        abstract_id = abstract_ref.get(_qname("w", "val"))
        if abstract_id is None:
            continue
        num_to_abstract[num_id] = abstract_id

    return NumberingDefinitions(abstract_levels=abstract_levels, num_to_abstract=num_to_abstract)


def _qname(prefix: str, tag: str) -> str:
    return f"{{{NS[prefix]}}}{tag}"


def _html_list_style(num_format: str) -> str | None:
    return {
        "decimal": None,
        "decimalZero": "decimal-leading-zero",
        "upperLetter": "upper-alpha",
        "lowerLetter": "lower-alpha",
        "upperRoman": "upper-roman",
        "lowerRoman": "lower-roman",
        "bullet": None,
    }.get(num_format)
