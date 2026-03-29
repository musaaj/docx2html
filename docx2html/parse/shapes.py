from __future__ import annotations

from dataclasses import dataclass

from lxml import etree

from ..ir.shapes import PrimitiveShape, ShapeGroup, ShapeNode, ShapeStyle
from ..warnings import FLOATING_SHAPE_IGNORED, INLINE_SHAPE_TEXT_IGNORED, unsupported_inline_shape

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "wpg": "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup",
    "wps": "http://schemas.microsoft.com/office/word/2010/wordprocessingShape",
}

SUPPORTED_PRESET_SHAPES = {"rect", "roundRect", "ellipse", "line"}


@dataclass(slots=True)
class ParsedInlineShape:
    node: ShapeNode
    width: int
    height: int
    alt: str | None = None


def parse_inline_shape(drawing: etree._Element, warnings: set[str]) -> ParsedInlineShape | None:
    if drawing.find("wp:anchor", namespaces=NS) is not None:
        warnings.add(FLOATING_SHAPE_IGNORED)
        return None

    inline = drawing.find("wp:inline", namespaces=NS)
    if inline is None:
        return None

    graphic_data = inline.find("a:graphic/a:graphicData", namespaces=NS)
    if graphic_data is None:
        return None
    if graphic_data.find("pic:pic", namespaces=NS) is not None:
        return None

    alt = _shape_alt_text(inline)
    extent = inline.find("wp:extent", namespaces=NS)
    root_width = _int_attr(extent, "cx", default=0)
    root_height = _int_attr(extent, "cy", default=0)

    shape = graphic_data.find("wps:wsp", namespaces=NS)
    if shape is not None:
        parsed = _parse_word_shape(shape, warnings, include_offset=False)
        if parsed is None:
            return None
        width = root_width or parsed.width
        height = root_height or parsed.height
        return ParsedInlineShape(node=parsed, width=max(1, width), height=max(1, height), alt=alt)

    group = graphic_data.find("wpg:wgp", namespaces=NS)
    if group is not None:
        parsed_group = _parse_shape_group(group, warnings, root_width=root_width, root_height=root_height)
        if parsed_group is None:
            return None
        width = root_width or parsed_group.width
        height = root_height or parsed_group.height
        return ParsedInlineShape(node=parsed_group, width=max(1, width), height=max(1, height), alt=alt)

    warnings.add(unsupported_inline_shape(_local_name(graphic_data[0]) if len(graphic_data) else "unknown"))
    return None


def _parse_shape_group(
    group: etree._Element,
    warnings: set[str],
    *,
    root_width: int,
    root_height: int,
) -> ShapeGroup | None:
    group_props = group.find("wpg:grpSpPr", namespaces=NS)
    group_xfrm = group_props.find("a:xfrm", namespaces=NS) if group_props is not None else None
    width = _int_attr(group_xfrm.find("a:ext", namespaces=NS) if group_xfrm is not None else None, "cx", default=root_width)
    height = _int_attr(group_xfrm.find("a:ext", namespaces=NS) if group_xfrm is not None else None, "cy", default=root_height)
    x = _int_attr(group_xfrm.find("a:off", namespaces=NS) if group_xfrm is not None else None, "x", default=0)
    y = _int_attr(group_xfrm.find("a:off", namespaces=NS) if group_xfrm is not None else None, "y", default=0)

    children: list[ShapeNode] = []
    for child in group:
        if child.tag == _qname("wps", "wsp"):
            parsed = _parse_word_shape(child, warnings, include_offset=True)
            if parsed is not None:
                children.append(parsed)
        elif child.tag == _qname("wpg", "wgp"):
            parsed_group = _parse_shape_group(child, warnings, root_width=width, root_height=height)
            if parsed_group is not None:
                children.append(parsed_group)
        elif child.tag in {_qname("wpg", "cxnSp"), _qname("pic", "pic")}:
            warnings.add(unsupported_inline_shape(_local_name(child)))

    if not children:
        warnings.add(unsupported_inline_shape("group"))
        return None

    if width <= 0:
        width = max((child.x + child.width for child in children), default=1)
    if height <= 0:
        height = max((child.y + child.height for child in children), default=1)
    return ShapeGroup(width=max(1, width), height=max(1, height), x=x, y=y, children=children)


def _parse_word_shape(shape: etree._Element, warnings: set[str], *, include_offset: bool) -> PrimitiveShape | None:
    if shape.find(".//wps:txbx", namespaces=NS) is not None or shape.find(".//w:t", namespaces=NS) is not None:
        warnings.add(INLINE_SHAPE_TEXT_IGNORED)

    shape_props = shape.find("wps:spPr", namespaces=NS)
    if shape_props is None:
        warnings.add(unsupported_inline_shape("missing-spPr"))
        return None

    geometry = shape_props.find("a:prstGeom", namespaces=NS)
    if geometry is None:
        warnings.add(unsupported_inline_shape("custom-geometry"))
        return None
    kind = geometry.get("prst") or "unknown"
    if kind not in SUPPORTED_PRESET_SHAPES:
        warnings.add(unsupported_inline_shape(kind))
        return None

    xfrm = shape_props.find("a:xfrm", namespaces=NS)
    off = xfrm.find("a:off", namespaces=NS) if xfrm is not None else None
    ext = xfrm.find("a:ext", namespaces=NS) if xfrm is not None else None
    x = _int_attr(off, "x", default=0) if include_offset else 0
    y = _int_attr(off, "y", default=0) if include_offset else 0
    width = max(1, _int_attr(ext, "cx", default=1))
    height = max(1, _int_attr(ext, "cy", default=1))
    return PrimitiveShape(
        kind=kind,
        x=x,
        y=y,
        width=width,
        height=height,
        style=_parse_shape_style(shape_props),
    )


def _parse_shape_style(shape_props: etree._Element) -> ShapeStyle:
    fill = _parse_fill(shape_props)
    line = shape_props.find("a:ln", namespaces=NS)
    stroke = _parse_fill(line) if line is not None else None
    stroke_width = _int_attr(line, "w") if line is not None else None
    if line is not None and line.find("a:noFill", namespaces=NS) is not None:
        stroke = None
    return ShapeStyle(fill=fill, stroke=stroke, stroke_width=stroke_width)


def _parse_fill(node: etree._Element | None) -> str | None:
    if node is None:
        return None
    if node.find("a:noFill", namespaces=NS) is not None:
        return None
    solid_fill = node.find("a:solidFill", namespaces=NS)
    if solid_fill is None:
        return None
    color = solid_fill.find("a:srgbClr", namespaces=NS)
    if color is None:
        return None
    value = color.get("val")
    if not value:
        return None
    return f"#{value}"


def _shape_alt_text(inline: etree._Element) -> str | None:
    doc_properties = inline.find("wp:docPr", namespaces=NS)
    if doc_properties is None:
        return None
    return doc_properties.get("descr") or doc_properties.get("title") or doc_properties.get("name")


def _int_attr(node: etree._Element | None, name: str, default: int | None = None) -> int:
    if node is None:
        return 0 if default is None else default
    value = node.get(name)
    if value is None:
        return 0 if default is None else default
    try:
        return int(value)
    except ValueError:
        return 0 if default is None else default


def _local_name(node: etree._Element) -> str:
    return etree.QName(node).localname


def _qname(prefix: str, local_name: str) -> str:
    return f"{{{NS[prefix]}}}{local_name}"
