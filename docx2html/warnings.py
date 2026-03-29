HEADERS_IGNORED = "headers_ignored"
FOOTERS_IGNORED = "footers_ignored"
HYPERLINKS_STRIPPED = "hyperlinks_stripped"
FLOATING_SHAPE_IGNORED = "floating_shape_ignored"
INLINE_SHAPE_TEXT_IGNORED = "inline_shape_text_ignored"


def unsupported_omml(tag_name: str) -> str:
    return f"unsupported_omml:{tag_name}"


def unsupported_inline_shape(kind: str) -> str:
    return f"inline_shape_unsupported:{kind}"
