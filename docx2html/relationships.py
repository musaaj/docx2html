from __future__ import annotations

from dataclasses import dataclass, field

from lxml import etree


NS = {
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
}


@dataclass(slots=True)
class DocumentRelationships:
    targets: dict[str, str] = field(default_factory=dict)

    def target_for(self, rel_id: str) -> str | None:
        return self.targets.get(rel_id)


def parse_document_relationships(root: etree._Element | None) -> DocumentRelationships:
    if root is None:
        return DocumentRelationships()

    targets: dict[str, str] = {}
    for relationship in root.findall("pr:Relationship", namespaces=NS):
        rel_id = relationship.get("Id")
        target = relationship.get("Target")
        if rel_id and target:
            targets[rel_id] = target
    return DocumentRelationships(targets=targets)
