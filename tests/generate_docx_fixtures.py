from __future__ import annotations

import base64
from pathlib import Path
from zipfile import ZipFile


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "docx"


def main() -> None:
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)

    fixtures: dict[str, dict[str, object]] = {
        "basic_formatting.docx": {
            "document_xml": """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:r><w:t>Hello </w:t></w:r>
      <w:r><w:rPr><w:b/></w:rPr><w:t>bold</w:t></w:r>
      <w:r><w:t> and </w:t></w:r>
      <w:r><w:rPr><w:i/></w:rPr><w:t>italic</w:t></w:r>
      <w:r><w:br/></w:r>
      <w:r><w:rPr><w:u w:val="single"/></w:rPr><w:t>underlined</w:t></w:r>
    </w:p>
  </w:body>
</w:document>
""",
        },
        "heading_links_headers.docx": {
            "document_xml": """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:body>
    <w:p>
      <w:pPr><w:pStyle w:val="Heading2"/></w:pPr>
      <w:r><w:t>Section Title</w:t></w:r>
    </w:p>
    <w:p>
      <w:r><w:t>Go to </w:t></w:r>
      <w:hyperlink r:id="rIdHyper">
        <w:r><w:t>Docs</w:t></w:r>
      </w:hyperlink>
    </w:p>
  </w:body>
</w:document>
""",
            "extra_files": {
                "word/header1.xml": b"<w:hdr xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'/>",
                "word/footer1.xml": b"<w:ftr xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'/>",
                "word/_rels/document.xml.rels": _document_rels_xml().encode("utf-8"),
            },
        },
        "fraction.docx": {
            "document_xml": _math_document(
                """\
<w:r><w:t>Result: </w:t></w:r>
<m:oMath>
  <m:f>
    <m:num><m:r><m:t>a</m:t></m:r></m:num>
    <m:den><m:r><m:t>b</m:t></m:r></m:den>
  </m:f>
</m:oMath>
"""
            ),
        },
        "display_sup_radical.docx": {
            "document_xml": _math_document(
                """\
<m:oMathPara>
  <m:oMath>
    <m:sSup>
      <m:e><m:r><m:t>x</m:t></m:r></m:e>
      <m:sup><m:r><m:t>2</m:t></m:r></m:sup>
    </m:sSup>
    <m:r><m:t>+</m:t></m:r>
    <m:rad>
      <m:e><m:r><m:t>y</m:t></m:r></m:e>
    </m:rad>
  </m:oMath>
</m:oMathPara>
"""
            ),
        },
        "acc_bar.docx": {
            "document_xml": _math_document(
                """\
<m:oMath>
  <m:acc>
    <m:accPr><m:chr m:val="^"/></m:accPr>
    <m:e><m:r><m:t>x</m:t></m:r></m:e>
  </m:acc>
  <m:r><m:t>+</m:t></m:r>
  <m:bar>
    <m:barPr><m:pos m:val="top"/></m:barPr>
    <m:e><m:r><m:t>y</m:t></m:r></m:e>
  </m:bar>
</m:oMath>
"""
            ),
        },
        "delimiters_group.docx": {
            "document_xml": _math_document(
                """\
<m:oMath>
  <m:d>
    <m:dPr>
      <m:begChr m:val="("/>
      <m:endChr m:val=")"/>
    </m:dPr>
    <m:e><m:r><m:t>a+b</m:t></m:r></m:e>
  </m:d>
  <m:r><m:t>+</m:t></m:r>
  <m:groupChr>
    <m:groupChrPr><m:pos m:val="top"/></m:groupChrPr>
    <m:e><m:r><m:t>z</m:t></m:r></m:e>
  </m:groupChr>
</m:oMath>
"""
            ),
        },
        "functions_limits_nary.docx": {
            "document_xml": _math_document(
                """\
<m:oMath>
  <m:func>
    <m:fName><m:r><m:t>sin</m:t></m:r></m:fName>
    <m:e>
      <m:d>
        <m:dPr>
          <m:begChr m:val="("/>
          <m:endChr m:val=")"/>
        </m:dPr>
        <m:e><m:r><m:t>x</m:t></m:r></m:e>
      </m:d>
    </m:e>
  </m:func>
  <m:r><m:t>+</m:t></m:r>
  <m:limLow>
    <m:e><m:r><m:t>lim</m:t></m:r></m:e>
    <m:lim><m:r><m:t>x→0</m:t></m:r></m:lim>
  </m:limLow>
  <m:r><m:t>+</m:t></m:r>
  <m:nary>
    <m:naryPr>
      <m:chr m:val="∑"/>
      <m:limLoc m:val="subSup"/>
    </m:naryPr>
    <m:sub><m:r><m:t>k=1</m:t></m:r></m:sub>
    <m:sup><m:r><m:t>n</m:t></m:r></m:sup>
    <m:e><m:r><m:t>x_k</m:t></m:r></m:e>
  </m:nary>
</m:oMath>
"""
            ),
        },
        "matrix.docx": {
            "document_xml": _math_document(
                """\
<m:oMath>
  <m:m>
    <m:mr>
      <m:e><m:r><m:t>a</m:t></m:r></m:e>
      <m:e><m:r><m:t>b</m:t></m:r></m:e>
    </m:mr>
    <m:mr>
      <m:e><m:r><m:t>c</m:t></m:r></m:e>
      <m:e><m:r><m:t>d</m:t></m:r></m:e>
    </m:mr>
  </m:m>
</m:oMath>
"""
            ),
        },
        "eqarr.docx": {
            "document_xml": _math_document(
                """\
<m:oMath>
  <m:eqArr>
    <m:e><m:r><m:t>x&amp;=&amp;1</m:t></m:r></m:e>
    <m:e><m:r><m:t>y&amp;=&amp;2</m:t></m:r></m:e>
  </m:eqArr>
</m:oMath>
"""
            ),
        },
        "box_phant_spre.docx": {
            "document_xml": _math_document(
                """\
<m:oMath>
  <m:box>
    <m:e><m:r><m:t>x+1</m:t></m:r></m:e>
  </m:box>
  <m:r><m:t>+</m:t></m:r>
  <m:borderBox>
    <m:e><m:r><m:t>y</m:t></m:r></m:e>
  </m:borderBox>
  <m:r><m:t>+</m:t></m:r>
  <m:phant>
    <m:e><m:r><m:t>z</m:t></m:r></m:e>
  </m:phant>
  <m:r><m:t>+</m:t></m:r>
  <m:sPre>
    <m:sub><m:r><m:t>i</m:t></m:r></m:sub>
    <m:sup><m:r><m:t>j</m:t></m:r></m:sup>
    <m:e><m:r><m:t>T</m:t></m:r></m:e>
  </m:sPre>
</m:oMath>
"""
            ),
        },
        "table_basic.docx": {
            "document_xml": """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:tbl>
      <w:tr>
        <w:tc><w:p><w:r><w:t>A1</w:t></w:r></w:p></w:tc>
        <w:tc><w:p><w:r><w:t>B1</w:t></w:r></w:p></w:tc>
      </w:tr>
      <w:tr>
        <w:tc><w:p><w:r><w:t>A2</w:t></w:r></w:p></w:tc>
        <w:tc><w:p><w:r><w:t>B2</w:t></w:r></w:p></w:tc>
      </w:tr>
    </w:tbl>
  </w:body>
</w:document>
""",
        },
        "table_merged_math.docx": {
            "document_xml": """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:tbl>
      <w:tr>
        <w:tc>
          <w:tcPr><w:vMerge w:val="restart"/></w:tcPr>
          <w:p><w:r><w:t>Top</w:t></w:r></w:p>
        </w:tc>
        <w:tc>
          <w:tcPr><w:gridSpan w:val="2"/></w:tcPr>
          <w:p>
            <m:oMath>
              <m:f>
                <m:num><m:r><m:t>a</m:t></m:r></m:num>
                <m:den><m:r><m:t>b</m:t></m:r></m:den>
              </m:f>
            </m:oMath>
          </w:p>
        </w:tc>
      </w:tr>
      <w:tr>
        <w:tc>
          <w:tcPr><w:vMerge/></w:tcPr>
          <w:p/>
        </w:tc>
        <w:tc><w:p><w:r><w:t>Bottom</w:t></w:r></w:p></w:tc>
        <w:tc><w:p><w:r><w:t>Right</w:t></w:r></w:p></w:tc>
      </w:tr>
    </w:tbl>
  </w:body>
</w:document>
""",
        },
        "list_nested.docx": {
            "document_xml": """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>
      <w:r><w:t>One</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="1"/><w:numId w:val="1"/></w:numPr></w:pPr>
      <w:r><w:t>Nested A</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="1"/><w:numId w:val="1"/></w:numPr></w:pPr>
      <w:r><w:t>Nested B</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>
      <w:r><w:t>Two</w:t></w:r>
    </w:p>
  </w:body>
</w:document>
""",
            "extra_files": {
                "word/numbering.xml": _numbering_xml().encode("utf-8"),
            },
        },
        "list_in_table.docx": {
            "document_xml": """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:tbl>
      <w:tr>
        <w:tc>
          <w:p>
            <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>
            <w:r><w:t>Cell item 1</w:t></w:r>
          </w:p>
          <w:p>
            <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>
            <w:r><w:t>Cell item 2</w:t></w:r>
          </w:p>
        </w:tc>
      </w:tr>
    </w:tbl>
  </w:body>
</w:document>
""",
            "extra_files": {
                "word/numbering.xml": _numbering_xml().encode("utf-8"),
            },
        },
        "image_inline.docx": {
            "document_xml": """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:body>
    <w:p>
      <w:r>
        <w:drawing>
          <wp:inline>
            <wp:docPr id="1" name="Picture 1" descr="Inline image"/>
            <a:graphic>
              <a:graphicData>
                <a:blip r:embed="rIdImage1"/>
              </a:graphicData>
            </a:graphic>
          </wp:inline>
        </w:drawing>
      </w:r>
    </w:p>
  </w:body>
</w:document>
""",
            "extra_files": {
                "word/_rels/document.xml.rels": _image_document_rels_xml().encode("utf-8"),
                "word/media/image1.png": _png_bytes(),
            },
        },
        "image_in_table.docx": {
            "document_xml": """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:body>
    <w:tbl>
      <w:tr>
        <w:tc>
          <w:p>
            <w:r>
              <w:drawing>
                <wp:inline>
                  <wp:docPr id="1" name="Picture 1" descr="Cell image"/>
                  <a:graphic>
                    <a:graphicData>
                      <a:blip r:embed="rIdImage1"/>
                    </a:graphicData>
                  </a:graphic>
                </wp:inline>
              </w:drawing>
            </w:r>
          </w:p>
        </w:tc>
      </w:tr>
    </w:tbl>
  </w:body>
</w:document>
""",
            "extra_files": {
                "word/_rels/document.xml.rels": _image_document_rels_xml().encode("utf-8"),
                "word/media/image1.png": _png_bytes(),
            },
        },
    }

    for name, payload in fixtures.items():
        build_docx(
            path=FIXTURE_DIR / name,
            document_xml=payload["document_xml"],
            extra_files=payload.get("extra_files"),
        )


def build_docx(path: Path, document_xml: str, extra_files: dict[str, bytes] | None = None) -> None:
    extra_files = extra_files or {}
    with ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", _content_types_xml())
        archive.writestr("_rels/.rels", _root_rels_xml())
        archive.writestr("docProps/app.xml", _app_xml())
        archive.writestr("docProps/core.xml", _core_xml())
        archive.writestr("word/document.xml", document_xml)
        archive.writestr("word/styles.xml", _styles_xml())
        archive.writestr("word/settings.xml", _settings_xml())
        archive.writestr("word/webSettings.xml", _web_settings_xml())
        archive.writestr("word/fontTable.xml", _font_table_xml())
        archive.writestr("word/theme/theme1.xml", _theme_xml())
        if "word/_rels/document.xml.rels" in extra_files:
            archive.writestr("word/_rels/document.xml.rels", extra_files["word/_rels/document.xml.rels"])
        else:
            archive.writestr("word/_rels/document.xml.rels", _document_rels_xml())
        for name, content in extra_files.items():
            if name == "word/_rels/document.xml.rels":
                continue
            archive.writestr(name, content)


def _math_document(inner: str) -> str:
    return f"""\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      {inner}
    </w:p>
  </w:body>
</w:document>
"""


def _content_types_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
  <Override PartName="/word/webSettings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.webSettings+xml"/>
  <Override PartName="/word/fontTable.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"/>
  <Override PartName="/word/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
</Types>
"""


def _root_rels_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
"""


def _document_rels_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdHyper" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.com/docs" TargetMode="External"/>
</Relationships>
"""


def _app_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
            xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Microsoft Office Word</Application>
</Properties>
"""


def _core_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
                   xmlns:dc="http://purl.org/dc/elements/1.1/"
                   xmlns:dcterms="http://purl.org/dc/terms/"
                   xmlns:dcmitype="http://purl.org/dc/dcmitype/"
                   xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>Fixture</dc:title>
</cp:coreProperties>
"""


def _styles_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
  </w:style>
</w:styles>
"""


def _settings_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>
"""


def _web_settings_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:webSettings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>
"""


def _font_table_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:fonts xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>
"""


def _theme_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Office Theme"/>
"""


def _numbering_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="0">
    <w:lvl w:ilvl="0">
      <w:numFmt w:val="decimal"/>
    </w:lvl>
    <w:lvl w:ilvl="1">
      <w:numFmt w:val="bullet"/>
    </w:lvl>
  </w:abstractNum>
  <w:num w:numId="1">
    <w:abstractNumId w:val="0"/>
  </w:num>
</w:numbering>
"""


def _image_document_rels_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdImage1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>
</Relationships>
"""


def _png_bytes() -> bytes:
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9WnKXu0AAAAASUVORK5CYII="
    )


if __name__ == "__main__":
    main()
