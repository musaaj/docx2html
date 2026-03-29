from __future__ import annotations

from dataclasses import dataclass
from html import escape

from ..ir.blocks import Heading, ListBlock, ListItem, Paragraph, Table, TableCell, TableRow
from ..ir.document import Document
from ..ir.inlines import Bold, Image, Inline, InlineShape, Italic, LineBreak, MathDisplay, MathInline, Tab, Text, Underline
from .mathlive import render_math_display, render_math_inline
from .svg import render_inline_shape_svg


def render_document(document: Document) -> str:
    return "".join(_render_block(block) for block in document.blocks)


def _render_block(block: Paragraph | Heading | Table | ListBlock) -> str:
    if isinstance(block, Heading):
        level = min(max(block.level, 1), 6)
        return f"<h{level}>{_render_inlines(block.inlines)}</h{level}>"
    if isinstance(block, Table):
        return _render_table(block)
    if isinstance(block, ListBlock):
        return _render_list(block)
    return f"<p>{_render_inlines(block.inlines)}</p>"


def _render_inlines(inlines: list[Inline]) -> str:
    return "".join(_render_inline(inline) for inline in inlines)


def _render_inline(inline: Inline) -> str:
    if isinstance(inline, Text):
        return escape(inline.value)
    if isinstance(inline, Bold):
        return f"<strong>{_render_inlines(inline.children)}</strong>"
    if isinstance(inline, Italic):
        return f"<em>{_render_inlines(inline.children)}</em>"
    if isinstance(inline, Underline):
        return f"<u>{_render_inlines(inline.children)}</u>"
    if isinstance(inline, LineBreak):
        return "<br>"
    if isinstance(inline, Tab):
        return "&emsp;"
    if isinstance(inline, MathInline):
        return render_math_inline(inline.node)
    if isinstance(inline, MathDisplay):
        return render_math_display(inline.node)
    if isinstance(inline, Image):
        alt = escape(inline.alt) if inline.alt else ""
        return f'<img src="{escape(inline.src)}" alt="{alt}">'
    if isinstance(inline, InlineShape):
        return render_inline_shape_svg(inline.node, inline.width, inline.height, inline.alt)
    raise TypeError(f"Unsupported inline node: {type(inline)!r}")


@dataclass(slots=True)
class _RenderedTableCell:
    html: str
    colspan: int = 1
    rowspan: int = 1


def _render_table(table: Table) -> str:
    rendered_rows = _build_rendered_table_rows(table.rows)
    rows_html = "".join(
        "<tr>"
        + "".join(_render_table_cell(cell) for cell in row)
        + "</tr>"
        for row in rendered_rows
    )
    return f"<table>{rows_html}</table>"


def _build_rendered_table_rows(rows: list[TableRow]) -> list[list[_RenderedTableCell]]:
    rendered_rows: list[list[_RenderedTableCell]] = []
    active_prev: list[_RenderedTableCell | None] = []

    for row in rows:
        current_row: list[_RenderedTableCell] = []
        active_next: list[_RenderedTableCell | None] = [None] * len(active_prev)
        column_index = 0

        for cell in row.cells:
            span = max(1, cell.grid_span)
            if cell.v_merge == "continue":
                column_index = _advance_to_active_column(active_prev, column_index)
                if column_index < len(active_prev):
                    origin = active_prev[column_index]
                    if origin is not None:
                        origin.rowspan += 1
                        _ensure_length(active_next, column_index + span)
                        for offset in range(span):
                            active_next[column_index + offset] = origin
                column_index += span
                continue

            column_index = _advance_past_active_columns(active_prev, column_index)
            rendered_cell = _RenderedTableCell(
                html=_render_cell_blocks(cell.blocks),
                colspan=span,
            )
            current_row.append(rendered_cell)
            _ensure_length(active_next, column_index + span)
            if cell.v_merge == "restart":
                for offset in range(span):
                    active_next[column_index + offset] = rendered_cell
            column_index += span

        rendered_rows.append(current_row)
        active_prev = active_next

    return rendered_rows


def _advance_to_active_column(active_cells: list[_RenderedTableCell | None], start: int) -> int:
    column_index = start
    while column_index < len(active_cells) and active_cells[column_index] is None:
        column_index += 1
    return column_index


def _advance_past_active_columns(active_cells: list[_RenderedTableCell | None], start: int) -> int:
    column_index = start
    while column_index < len(active_cells) and active_cells[column_index] is not None:
        column_index += 1
    return column_index


def _ensure_length(values: list[_RenderedTableCell | None], target_length: int) -> None:
    while len(values) < target_length:
        values.append(None)


def _render_cell_blocks(blocks: list[Paragraph | Heading | Table | ListBlock]) -> str:
    return "".join(_render_block(block) for block in blocks)


def _render_table_cell(cell: _RenderedTableCell) -> str:
    attrs: list[str] = []
    if cell.colspan > 1:
        attrs.append(f' colspan="{cell.colspan}"')
    if cell.rowspan > 1:
        attrs.append(f' rowspan="{cell.rowspan}"')
    return f"<td{''.join(attrs)}>{cell.html}</td>"


def _render_list(block: ListBlock) -> str:
    tag = "ul" if block.kind == "ul" else "ol"
    attrs = _render_list_attrs(block)
    items_html = "".join(_render_list_item(item) for item in block.items)
    return f"<{tag}{attrs}>{items_html}</{tag}>"


def _render_list_attrs(block: ListBlock) -> str:
    if block.kind != "ol" or block.style is None:
        return ""
    type_attr = {
        "upper-alpha": "A",
        "lower-alpha": "a",
        "upper-roman": "I",
        "lower-roman": "i",
    }.get(block.style)
    if type_attr is not None:
        return f' type="{type_attr}"'
    return f' style="list-style-type: {escape(block.style)}"'


def _render_list_item(item: ListItem) -> str:
    if not item.blocks:
        return "<li></li>"

    rendered_parts: list[str] = []
    first_block = item.blocks[0]
    if isinstance(first_block, Paragraph):
        rendered_parts.append(_render_inlines(first_block.inlines))
        remaining_blocks = item.blocks[1:]
    else:
        rendered_parts.append(_render_block(first_block))
        remaining_blocks = item.blocks[1:]

    rendered_parts.extend(_render_block(block) for block in remaining_blocks)
    return f"<li>{''.join(rendered_parts)}</li>"
