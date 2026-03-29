from __future__ import annotations

from html import escape

from ..ir.shapes import PrimitiveShape, ShapeGroup, ShapeNode, ShapeStyle

EMU_PER_PIXEL = 9525


def render_inline_shape_svg(node: ShapeNode, width: int, height: int, alt: str | None = None) -> str:
    pixel_width = _pixel_size(width)
    pixel_height = _pixel_size(height)
    attrs = [
        'xmlns="http://www.w3.org/2000/svg"',
        f'viewBox="0 0 {width} {height}"',
        f'width="{pixel_width}"',
        f'height="{pixel_height}"',
    ]
    if alt:
        attrs.append('role="img"')
        attrs.append(f'aria-label="{escape(alt, quote=True)}"')
    body = _render_shape_node(node)
    return f"<svg {' '.join(attrs)}>{body}</svg>"


def _render_shape_node(node: ShapeNode) -> str:
    if isinstance(node, PrimitiveShape):
        return _render_primitive(node)
    if isinstance(node, ShapeGroup):
        body = "".join(_render_shape_node(child) for child in node.children)
        if node.x or node.y:
            return f'<g transform="translate({node.x} {node.y})">{body}</g>'
        return f"<g>{body}</g>"
    raise TypeError(f"Unsupported shape node: {type(node)!r}")


def _render_primitive(node: PrimitiveShape) -> str:
    style = _render_style(node.style)
    if node.kind == "rect":
        return f'<rect x="{node.x}" y="{node.y}" width="{node.width}" height="{node.height}"{style} />'
    if node.kind == "roundRect":
        radius = max(1, min(node.width, node.height) // 8)
        return (
            f'<rect x="{node.x}" y="{node.y}" width="{node.width}" height="{node.height}"'
            f' rx="{radius}" ry="{radius}"{style} />'
        )
    if node.kind == "ellipse":
        return (
            f'<ellipse cx="{node.x + (node.width / 2)}" cy="{node.y + (node.height / 2)}"'
            f' rx="{node.width / 2}" ry="{node.height / 2}"{style} />'
        )
    if node.kind == "line":
        return (
            f'<line x1="{node.x}" y1="{node.y}" x2="{node.x + node.width}" y2="{node.y + node.height}"'
            f'{style} />'
        )
    raise TypeError(f"Unsupported primitive shape: {node.kind!r}")


def _render_style(style: ShapeStyle) -> str:
    attrs: list[str] = []
    attrs.append(f' fill="{escape(style.fill, quote=True)}"' if style.fill else ' fill="none"')
    attrs.append(f' stroke="{escape(style.stroke, quote=True)}"' if style.stroke else ' stroke="none"')
    if style.stroke and style.stroke_width:
        attrs.append(f' stroke-width="{style.stroke_width}"')
    return "".join(attrs)


def _pixel_size(value: int) -> str:
    pixels = value / EMU_PER_PIXEL
    if pixels.is_integer():
        return str(int(pixels))
    return f"{pixels:.2f}".rstrip("0").rstrip(".")
