HEADERS_IGNORED = "headers_ignored"
FOOTERS_IGNORED = "footers_ignored"
HYPERLINKS_STRIPPED = "hyperlinks_stripped"


def unsupported_omml(tag_name: str) -> str:
    return f"unsupported_omml:{tag_name}"
