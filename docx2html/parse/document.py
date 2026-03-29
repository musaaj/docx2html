from __future__ import annotations

from collections.abc import Iterable

from lxml import etree

from ..ir.blocks import Heading, ListBlock, ListItem, Paragraph, Table, TableCell, TableRow
from ..ir.document import Document
from ..ir.inlines import Bold, Image, Inline, InlineShape, Italic, LineBreak, MathDisplay, MathInline, Tab, Text, Underline
from ..math_settings import MathSettings
from ..media import ImageResolver
from ..numbering import NumberingDefinitions
from .shapes import parse_inline_shape
from .math_omml import parse_oMath, parse_oMathPara
from ..warnings import HYPERLINKS_STRIPPED

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "wpg": "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup",
    "wps": "http://schemas.microsoft.com/office/word/2010/wordprocessingShape",
}


def parse_document(
    root: etree._Element,
    warnings: set[str],
    numbering: NumberingDefinitions | None = None,
    image_resolver: ImageResolver | None = None,
    math_settings: MathSettings | None = None,
) -> Document:
    body = root.find("w:body", namespaces=NS)
    document = Document()
    if body is None:
        return document

    document.blocks.extend(
        _parse_block_children(
            body,
            warnings,
            numbering or NumberingDefinitions(),
            image_resolver,
            math_settings or MathSettings(),
        )
    )

    return document


def _parse_block_children(
    parent: etree._Element,
    warnings: set[str],
    numbering: NumberingDefinitions,
    image_resolver: ImageResolver | None,
    math_settings: MathSettings,
) -> list[Paragraph | Heading | Table | ListBlock]:
    blocks: list[Paragraph | Heading | Table] = []
    for child in parent:
        if child.tag == _qname("w", "p"):
            block = _parse_paragraph(child, warnings, numbering, image_resolver, math_settings)
            if block is not None:
                blocks.append(block)
        elif child.tag == _qname("w", "tbl"):
            blocks.append(_parse_table(child, warnings, numbering, image_resolver, math_settings))
    return _normalize_adjacent_lists(_coalesce_lists(blocks))


def _parse_paragraph(
    node: etree._Element,
    warnings: set[str],
    numbering: NumberingDefinitions,
    image_resolver: ImageResolver | None,
    math_settings: MathSettings,
) -> Paragraph | Heading | None:
    paragraph_style = _paragraph_style(node)
    list_level, list_kind, list_style = _paragraph_list_info(node, numbering)
    inlines = list(_parse_paragraph_children(node, warnings, image_resolver, math_settings))

    if not _has_visible_inline_content(inlines):
        if list_level is not None and list_kind is not None:
            return Paragraph(
                inlines=[],
                style=paragraph_style,
                list_level=list_level,
                list_kind=list_kind,
                list_style=list_style,
            )
        return None

    heading_level = _heading_level(paragraph_style)
    if heading_level is not None:
        return Heading(level=heading_level, inlines=inlines)
    return Paragraph(
        inlines=inlines,
        style=paragraph_style,
        list_level=list_level,
        list_kind=list_kind,
        list_style=list_style,
    )


def _parse_table(
    node: etree._Element,
    warnings: set[str],
    numbering: NumberingDefinitions,
    image_resolver: ImageResolver | None,
    math_settings: MathSettings,
) -> Table:
    rows: list[TableRow] = []
    for child in node:
        if child.tag == _qname("w", "tr"):
            rows.append(_parse_table_row(child, warnings, numbering, image_resolver, math_settings))
    return Table(rows=rows)


def _parse_table_row(
    node: etree._Element,
    warnings: set[str],
    numbering: NumberingDefinitions,
    image_resolver: ImageResolver | None,
    math_settings: MathSettings,
) -> TableRow:
    cells: list[TableCell] = []
    for child in node:
        if child.tag == _qname("w", "tc"):
            cells.append(_parse_table_cell(child, warnings, numbering, image_resolver, math_settings))
    return TableRow(cells=cells)


def _parse_table_cell(
    node: etree._Element,
    warnings: set[str],
    numbering: NumberingDefinitions,
    image_resolver: ImageResolver | None,
    math_settings: MathSettings,
) -> TableCell:
    properties = node.find("w:tcPr", namespaces=NS)
    grid_span = _grid_span(properties)
    v_merge = _vertical_merge(properties)
    blocks = _parse_block_children(node, warnings, numbering, image_resolver, math_settings)
    return TableCell(blocks=blocks, grid_span=grid_span, v_merge=v_merge)


def _parse_paragraph_children(
    node: etree._Element,
    warnings: set[str],
    image_resolver: ImageResolver | None,
    math_settings: MathSettings,
) -> Iterable[Inline]:
    for child in node:
        if child.tag == _qname("w", "r"):
            yield from _parse_run(child, image_resolver, warnings)
        elif child.tag == _qname("w", "hyperlink"):
            warnings.add(HYPERLINKS_STRIPPED)
            for run in child.findall("w:r", namespaces=NS):
                yield from _parse_run(run, image_resolver, warnings)
        elif child.tag == _qname("m", "oMath"):
            yield MathInline(node=parse_oMath(child, warnings, math_settings))
        elif child.tag == _qname("m", "oMathPara"):
            yield MathDisplay(node=parse_oMathPara(child, warnings, math_settings))


def _parse_run(node: etree._Element, image_resolver: ImageResolver | None, warnings: set[str]) -> Iterable[Inline]:
    run_properties = node.find("w:rPr", namespaces=NS)
    is_bold = _has_on_property(run_properties, "b")
    is_italic = _has_on_property(run_properties, "i")
    is_underline = _has_underline(run_properties)

    for child in node:
        if child.tag == _qname("w", "t"):
            inline: Inline = Text(child.text or "")
            inline = _apply_run_styles(inline, is_bold=is_bold, is_italic=is_italic, is_underline=is_underline)
            yield inline
        elif child.tag == _qname("w", "br"):
            yield LineBreak()
        elif child.tag == _qname("w", "tab"):
            yield Tab()
        elif child.tag == _qname("w", "drawing"):
            drawing_inline = _parse_drawing(child, image_resolver, warnings)
            if drawing_inline is not None:
                yield drawing_inline


def _apply_run_styles(inline: Inline, *, is_bold: bool, is_italic: bool, is_underline: bool) -> Inline:
    if is_underline:
        inline = Underline(children=[inline])
    if is_italic:
        inline = Italic(children=[inline])
    if is_bold:
        inline = Bold(children=[inline])
    return inline


def _has_visible_inline_content(inlines: list[Inline]) -> bool:
    for inline in inlines:
        if _inline_has_visible_content(inline):
            return True
    return False


def _inline_has_visible_content(inline: Inline) -> bool:
    if isinstance(inline, Text):
        return bool(inline.value)
    if isinstance(inline, (Bold, Italic, Underline)):
        return _has_visible_inline_content(inline.children)
    return True


def _parse_drawing(node: etree._Element, image_resolver: ImageResolver | None, warnings: set[str]) -> Image | InlineShape | None:
    image_inline = _parse_drawing_image(node, image_resolver)
    if image_inline is not None:
        return image_inline
    parsed_shape = parse_inline_shape(node, warnings)
    if parsed_shape is None:
        return None
    return InlineShape(
        node=parsed_shape.node,
        width=parsed_shape.width,
        height=parsed_shape.height,
        alt=parsed_shape.alt,
    )


def _parse_drawing_image(node: etree._Element, image_resolver: ImageResolver | None) -> Image | None:
    if image_resolver is None:
        return None
    graphic_data = node.find("wp:inline/a:graphic/a:graphicData", namespaces=NS)
    if graphic_data is None:
        return None
    if graphic_data.find("wps:wsp", namespaces=NS) is not None or graphic_data.find("wpg:wgp", namespaces=NS) is not None:
        return None
    blip = graphic_data.find(".//a:blip", namespaces=NS)
    if blip is None:
        return None
    rel_id = blip.get(_qname("r", "embed"))
    if rel_id is None:
        return None
    doc_properties = node.find(".//wp:docPr", namespaces=NS)
    alt_text = None
    if doc_properties is not None:
        alt_text = doc_properties.get("descr") or doc_properties.get("title") or doc_properties.get("name")
    resolved = image_resolver.resolve(rel_id, alt_text)
    if resolved is None:
        return None
    src, alt = resolved
    return Image(src=src, alt=alt)


def _paragraph_style(node: etree._Element) -> str | None:
    style = node.find("w:pPr/w:pStyle", namespaces=NS)
    if style is None:
        return None
    return style.get(_qname("w", "val"))


def _heading_level(style: str | None) -> int | None:
    if not style:
        return None
    if style.startswith("Heading") and style[7:].isdigit():
        return int(style[7:])
    return None


def _paragraph_list_info(
    node: etree._Element,
    numbering: NumberingDefinitions,
) -> tuple[int | None, str | None, str | None]:
    num_properties = node.find("w:pPr/w:numPr", namespaces=NS)
    if num_properties is None:
        return None, None, None
    level_node = num_properties.find("w:ilvl", namespaces=NS)
    num_id_node = num_properties.find("w:numId", namespaces=NS)
    if level_node is None or num_id_node is None:
        return None, None, None
    level_value = level_node.get(_qname("w", "val"))
    num_id_value = num_id_node.get(_qname("w", "val"))
    if level_value is None or num_id_value is None:
        return None, None, None
    try:
        level = int(level_value)
    except ValueError:
        return None, None, None
    list_kind = numbering.list_kind_for(num_id_value, level)
    if list_kind is None:
        return None, None, None
    return level, list_kind, numbering.list_style_for(num_id_value, level)


def _has_on_property(run_properties: etree._Element | None, name: str) -> bool:
    if run_properties is None:
        return False
    prop = run_properties.find(f"w:{name}", namespaces=NS)
    if prop is None:
        return False
    value = prop.get(_qname("w", "val"))
    return value not in {"0", "false", "off"}


def _has_underline(run_properties: etree._Element | None) -> bool:
    if run_properties is None:
        return False
    underline = run_properties.find("w:u", namespaces=NS)
    if underline is None:
        return False
    value = underline.get(_qname("w", "val"), "single")
    return value != "none"


def _grid_span(properties: etree._Element | None) -> int:
    if properties is None:
        return 1
    grid_span = properties.find("w:gridSpan", namespaces=NS)
    if grid_span is None:
        return 1
    value = grid_span.get(_qname("w", "val"))
    if value is None:
        return 1
    try:
        return max(1, int(value))
    except ValueError:
        return 1


def _vertical_merge(properties: etree._Element | None) -> str | None:
    if properties is None:
        return None
    v_merge = properties.find("w:vMerge", namespaces=NS)
    if v_merge is None:
        return None
    value = v_merge.get(_qname("w", "val"))
    if value in {None, "continue"}:
        return "continue"
    if value == "restart":
        return "restart"
    return value


def _coalesce_lists(blocks: list[Paragraph | Heading | Table]) -> list[Paragraph | Heading | Table | ListBlock]:
    result: list[Paragraph | Heading | Table | ListBlock] = []
    index = 0
    while index < len(blocks):
        block = blocks[index]
        if isinstance(block, Paragraph) and block.list_level is not None and block.list_kind is not None:
            list_block, index = _consume_list(blocks, index, block.list_level, block.list_kind, block.list_style)
            result.append(list_block)
            continue
        result.append(block)
        index += 1
    return result


def _normalize_adjacent_lists(
    blocks: list[Paragraph | Heading | Table | ListBlock],
) -> list[Paragraph | Heading | Table | ListBlock]:
    normalized: list[Paragraph | Heading | Table | ListBlock] = []

    for block in blocks:
        if isinstance(block, ListBlock):
            _normalize_list_block(block)
            _drop_empty_list_items(block)
            if not block.items:
                continue

            if _attach_exam_choice_list(normalized, block):
                continue
            if normalized and isinstance(normalized[-1], ListBlock) and _can_merge_adjacent_lists(normalized[-1], block):
                normalized[-1].items.extend(block.items)
                continue

        normalized.append(block)

    return normalized


def _normalize_list_block(block: ListBlock) -> None:
    for item in block.items:
        item.blocks = _normalize_adjacent_lists(item.blocks)


def _drop_empty_list_items(block: ListBlock) -> None:
    block.items = [item for item in block.items if _list_item_has_visible_content(item)]


def _list_item_has_visible_content(item: ListItem) -> bool:
    for block in item.blocks:
        if isinstance(block, Paragraph):
            if _has_visible_inline_content(block.inlines):
                return True
            continue
        if isinstance(block, Heading):
            if _has_visible_inline_content(block.inlines):
                return True
            continue
        if isinstance(block, Table):
            return True
        if isinstance(block, ListBlock):
            if bool(block.items):
                return True
    return False


def _attach_exam_choice_list(
    normalized: list[Paragraph | Heading | Table | ListBlock],
    block: ListBlock,
) -> bool:
    if not normalized or not isinstance(normalized[-1], ListBlock):
        return False
    previous = normalized[-1]
    if not _is_question_list(previous) or not _is_choice_list(block):
        return False
    previous.items[-1].blocks.append(block)
    return True


def _is_question_list(block: ListBlock) -> bool:
    return block.kind == "ol" and block.style in {None, "decimal-leading-zero"} and bool(block.items)


def _is_choice_list(block: ListBlock) -> bool:
    return block.kind == "ol" and block.style in {
        "upper-alpha",
        "lower-alpha",
        "upper-roman",
        "lower-roman",
    }


def _can_merge_adjacent_lists(left: ListBlock, right: ListBlock) -> bool:
    return left.kind == right.kind and left.style == right.style


def _consume_list(
    blocks: list[Paragraph | Heading | Table],
    index: int,
    level: int,
    kind: str,
    style: str | None,
) -> tuple[ListBlock, int]:
    list_block = ListBlock(kind=kind, style=style)

    while index < len(blocks):
        block = blocks[index]
        if not isinstance(block, Paragraph) or block.list_level is None or block.list_kind is None:
            break
        if block.list_level < level:
            break
        if block.list_level > level:
            if not list_block.items:
                break
            nested_list, index = _consume_list(blocks, index, block.list_level, block.list_kind, block.list_style)
            list_block.items[-1].blocks.append(nested_list)
            continue
        if block.list_kind != kind or block.list_style != style:
            break

        paragraph = Paragraph(inlines=block.inlines, style=block.style)
        list_block.items.append(ListItem(blocks=[paragraph]))
        index += 1

    return list_block, index


def _qname(prefix: str, tag: str) -> str:
    return f"{{{NS[prefix]}}}{tag}"
