from __future__ import annotations

import base64
from io import BytesIO
from zipfile import ZipFile

from docx2html import ConvertOptions, convert_docx


def test_converts_paragraphs_and_inline_formatting() -> None:
    document_xml = """\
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
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == "<p>Hello <strong>bold</strong> and <em>italic</em><br><u>underlined</u></p>"
    assert result.warnings == []
    assert result.meta["has_math"] is False


def test_converts_tabs_to_visible_spacing() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:r><w:t>Opening stock</w:t><w:tab/><w:tab/><w:t>200,000</w:t></w:r>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == "<p>Opening stock&emsp;&emsp;200,000</p>"


def test_converts_heading_styles() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:pPr><w:pStyle w:val="Heading2"/></w:pPr>
      <w:r><w:t>Section Title</w:t></w:r>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == "<h2>Section Title</h2>"


def test_strips_hyperlinks_but_keeps_visible_text() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:body>
    <w:p>
      <w:r><w:t>Go to </w:t></w:r>
      <w:hyperlink r:id="rId1">
        <w:r><w:t>Docs</w:t></w:r>
      </w:hyperlink>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == "<p>Go to Docs</p>"
    assert result.warnings == ["hyperlinks_stripped"]


def test_reports_headers_and_footers_as_ignored() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>Body</w:t></w:r></w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={
                "word/header1.xml": b"<w:hdr xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'/>",
                "word/footer1.xml": b"<w:ftr xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'/>",
            },
        )
    )

    assert result.html == "<p>Body</p>"
    assert result.warnings == ["footers_ignored", "headers_ignored"]


def test_reports_unsupported_omml_nodes() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:r><m:t>x</m:t></m:r>
        <m:foo/>
        <m:r><m:t>+1</m:t></m:r>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="x+1">x+1</math-span></p>'
    assert result.warnings == ["unsupported_omml:foo"]


def test_strips_empty_paragraphs_and_empty_list_items() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p/>
    <w:p>
      <w:r><w:t></w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr>
        <w:numPr>
          <w:ilvl w:val="0"/>
          <w:numId w:val="1"/>
        </w:numPr>
      </w:pPr>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={"word/numbering.xml": _numbering_xml().encode("utf-8")},
        )
    )

    assert result.html == ""


def test_converts_inline_omml_fraction_to_math_span() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <w:r><w:t>Result: </w:t></w:r>
      <m:oMath>
        <m:f>
          <m:num><m:r><m:t>a</m:t></m:r></m:num>
          <m:den><m:r><m:t>b</m:t></m:r></m:den>
        </m:f>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p>Result: <math-span data-latex="\\frac{a}{b}">\\frac{a}{b}</math-span></p>'
    assert result.meta["has_math"] is True


def test_converts_omml_small_fraction_to_tfrac() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:f>
          <m:fPr><m:smallFrac m:val="1"/></m:fPr>
          <m:num><m:r><m:t>a</m:t></m:r></m:num>
          <m:den><m:r><m:t>b</m:t></m:r></m:den>
        </m:f>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\tfrac{a}{b}">\\tfrac{a}{b}</math-span></p>'
    assert result.warnings == []


def test_converts_omml_linear_fraction_type() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:f>
          <m:fPr><m:type m:val="lin"/></m:fPr>
          <m:num><m:r><m:t>x+1</m:t></m:r></m:num>
          <m:den><m:r><m:t>y-1</m:t></m:r></m:den>
        </m:f>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="x+1 / y-1">x+1 / y-1</math-span></p>'
    assert result.warnings == []


def test_converts_omml_nobar_fraction_type() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:f>
          <m:fPr><m:type m:val="noBar"/></m:fPr>
          <m:num><m:r><m:t>a</m:t></m:r></m:num>
          <m:den><m:r><m:t>b</m:t></m:r></m:den>
        </m:f>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\genfrac{}{}{0pt}{}{a}{b}">\\genfrac{}{}{0pt}{}{a}{b}</math-span></p>'
    assert result.warnings == []


def test_applies_document_math_settings_to_fractions() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:f>
          <m:num><m:r><m:t>a</m:t></m:r></m:num>
          <m:den><m:r><m:t>b</m:t></m:r></m:den>
        </m:f>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    settings_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <m:mathPr>
    <m:smallFrac m:val="1"/>
  </m:mathPr>
</w:settings>
"""
    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={"word/settings.xml": settings_xml.encode("utf-8")},
        )
    )

    assert result.html == '<p><math-span data-latex="\\tfrac{a}{b}">\\tfrac{a}{b}</math-span></p>'
    assert result.warnings == []


def test_converts_display_omml_superscript_and_radical_to_math_div() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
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
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-div data-latex="x^{2}+\\sqrt{y}">x^{2}+\\sqrt{y}</math-div></p>'
    assert result.meta["has_math"] is True


def test_converts_omml_radical_with_hidden_degree_as_plain_sqrt() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:rad>
          <m:radPr><m:degHide m:val="1"/></m:radPr>
          <m:deg><m:r><m:t>3</m:t></m:r></m:deg>
          <m:e><m:r><m:t>x</m:t></m:r></m:e>
        </m:rad>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\sqrt{x}">\\sqrt{x}</math-span></p>'
    assert result.warnings == []


def test_consumes_omml_paragraph_properties_without_warnings() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMathPara>
        <m:oMathParaPr>
          <m:jc m:val="left"/>
        </m:oMathParaPr>
        <m:oMath>
          <m:r><m:t>x</m:t></m:r>
        </m:oMath>
      </m:oMathPara>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-div data-latex="x">x</math-div></p>'
    assert result.warnings == []


def test_converts_normal_math_run_text_without_function_normalization() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:r>
          <m:rPr>
            <m:nor m:val="1"/>
            <m:sty m:val="p"/>
            <m:scr m:val="roman"/>
          </m:rPr>
          <m:t>sin</m:t>
        </m:r>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\mathrm{sin}">\\mathrm{sin}</math-span></p>'
    assert result.warnings == []


def test_preserves_math_run_style_and_script_properties() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:r>
          <m:rPr>
            <m:sty m:val="b"/>
            <m:scr m:val="roman"/>
          </m:rPr>
          <m:t>A</m:t>
        </m:r>
        <m:r><m:t>+</m:t></m:r>
        <m:r>
          <m:rPr>
            <m:sty m:val="i"/>
            <m:scr m:val="script"/>
            <m:lit m:val="1"/>
          </m:rPr>
          <m:t>BC</m:t>
        </m:r>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\mathbf{\\mathrm{A}}+\\mathit{\\mathcal{{BC}}}">\\mathbf{\\mathrm{A}}+\\mathit{\\mathcal{{BC}}}</math-span></p>'
    assert result.warnings == []


def test_converts_omml_accent_and_bar() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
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
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\hat{x}+\\overline{y}">\\hat{x}+\\overline{y}</math-span></p>'


def test_converts_omml_delimiters_and_group_character() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:d>
          <m:dPr>
            <m:begChr m:val="("/>
            <m:endChr m:val=")"/>
          </m:dPr>
          <m:e>
            <m:r><m:t>a+b</m:t></m:r>
          </m:e>
        </m:d>
        <m:r><m:t>+</m:t></m:r>
        <m:groupChr>
          <m:groupChrPr><m:pos m:val="top"/></m:groupChrPr>
          <m:e><m:r><m:t>z</m:t></m:r></m:e>
        </m:groupChr>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\left(a+b\\right)+\\overbrace{z}">\\left(a+b\\right)+\\overbrace{z}</math-span></p>'


def test_converts_complex_omml_delimiter_with_separator_and_exponent() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:d>
          <m:dPr>
            <m:sepChr m:val="+"/>
            <m:endChr m:val=""/>
          </m:dPr>
          <m:e><m:r><m:t>a</m:t></m:r></m:e>
          <m:e>
            <m:r><m:t>b</m:t></m:r>
            <m:sSup>
              <m:e><m:r><m:t>)</m:t></m:r></m:e>
              <m:sup><m:r><m:t>2</m:t></m:r></m:sup>
            </m:sSup>
          </m:e>
        </m:d>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\left(a+b\\right)^{2}">\\left(a+b\\right)^{2}</math-span></p>'


def test_converts_default_parenthesized_delimiter_without_explicit_chars() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:d>
          <m:e><m:r><m:t>x-3)(x+3</m:t></m:r></m:e>
        </m:d>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\left(x-3)(x+3\\right)">\\left(x-3)(x+3\\right)</math-span></p>'


def test_converts_nongrowing_omml_delimiter_without_left_right() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:d>
          <m:dPr>
            <m:begChr m:val="["/>
            <m:endChr m:val="]"/>
            <m:grow m:val="0"/>
            <m:shp m:val="centered"/>
          </m:dPr>
          <m:e><m:r><m:t>x+1</m:t></m:r></m:e>
        </m:d>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="[x+1]">[x+1]</math-span></p>'
    assert result.warnings == []


def test_converts_omml_function_application() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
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
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\sin\\left(x\\right)">\\sin\\left(x\\right)</math-span></p>'


def test_splits_text_prefix_from_superscript_base() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:sSup>
          <m:e>
            <m:r><m:t xml:space="preserve">hint: </m:t></m:r>
            <m:r><m:t>b</m:t></m:r>
          </m:e>
          <m:sup><m:r><m:t>2</m:t></m:r></m:sup>
        </m:sSup>
        <m:r><m:t>-4ac=0</m:t></m:r>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="hint: b^{2}-4ac=0">hint: b^{2}-4ac=0</math-span></p>'


def test_converts_omml_lower_and_upper_limits() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:limLow>
          <m:e><m:r><m:t>lim</m:t></m:r></m:e>
          <m:lim><m:r><m:t>x→0</m:t></m:r></m:lim>
        </m:limLow>
        <m:r><m:t>+</m:t></m:r>
        <m:limUpp>
          <m:e><m:r><m:t>max</m:t></m:r></m:e>
          <m:lim><m:r><m:t>n→∞</m:t></m:r></m:lim>
        </m:limUpp>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\underset{x\\to 0}{\\lim}+\\overset{n\\to \\infty}{\\max}">\\underset{x\\to 0}{\\lim}+\\overset{n\\to \\infty}{\\max}</math-span></p>'


def test_converts_known_function_names_to_canonical_latex_macros() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:func>
          <m:fName><m:r><m:t>cos</m:t></m:r></m:fName>
          <m:e><m:r><m:t>θ</m:t></m:r></m:e>
        </m:func>
        <m:r><m:t>+</m:t></m:r>
        <m:func>
          <m:fName><m:r><m:t>g</m:t></m:r></m:fName>
          <m:e><m:r><m:t>x</m:t></m:r></m:e>
        </m:func>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\cos\\theta+\\operatorname{g}x">\\cos\\theta+\\operatorname{g}x</math-span></p>'


def test_converts_omml_nary_with_explicit_limit_placement() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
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
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\sum\\nolimits_{k=1}^{n}x_k">\\sum\\nolimits_{k=1}^{n}x_k</math-span></p>'


def test_applies_document_math_settings_to_nary_and_consumes_ctrlpr() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"
            xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml">
  <w:body>
    <w:p>
      <m:oMath>
        <m:nary>
          <m:naryPr>
            <m:chr m:val="∑"/>
            <m:ctrlPr>
              <w:rPr>
                <w:b/>
              </w:rPr>
            </m:ctrlPr>
          </m:naryPr>
          <m:sub><m:r><m:t>k=1</m:t></m:r></m:sub>
          <m:sup><m:r><m:t>n</m:t></m:r></m:sup>
          <m:e><m:r><m:t>x_k</m:t></m:r></m:e>
        </m:nary>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    settings_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <m:mathPr>
    <m:naryLim m:val="undOvr"/>
  </m:mathPr>
</w:settings>
"""
    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={"word/settings.xml": settings_xml.encode("utf-8")},
        )
    )

    assert result.html == '<p><math-span data-latex="\\sum\\limits_{k=1}^{n}x_k">\\sum\\limits_{k=1}^{n}x_k</math-span></p>'
    assert result.warnings == []


def test_normalizes_common_unicode_math_symbols() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:r><m:t>sin⁡θ=π×2</m:t></m:r>
        <m:r><m:t xml:space="preserve"> and </m:t></m:r>
        <m:r><m:t>y∝x→∞</m:t></m:r>
        <m:r><m:t xml:space="preserve"> and </m:t></m:r>
        <m:sSup>
          <m:e><m:r><m:t>60</m:t></m:r></m:e>
          <m:sup><m:r><m:t>∘</m:t></m:r></m:sup>
        </m:sSup>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\sin \\theta=\\pi \\times 2 and y\\propto x\\to \\infty and 60^{\\circ}">\\sin \\theta=\\pi \\times 2 and y\\propto x\\to \\infty and 60^{\\circ}</math-span></p>'


def test_converts_omml_matrix() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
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
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\begin{matrix}a &amp; b \\\\ c &amp; d\\end{matrix}">\\begin{matrix}a &amp; b \\\\ c &amp; d\\end{matrix}</math-span></p>'


def test_converts_omml_equation_array() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:eqArr>
          <m:e><m:r><m:t>x&amp;=&amp;1</m:t></m:r></m:e>
          <m:e><m:r><m:t>y&amp;=&amp;2</m:t></m:r></m:e>
        </m:eqArr>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\begin{aligned}x&amp;=&amp;1 \\\\ y&amp;=&amp;2\\end{aligned}">\\begin{aligned}x&amp;=&amp;1 \\\\ y&amp;=&amp;2\\end{aligned}</math-span></p>'


def test_converts_omml_matrix_properties_to_aligned_array() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:m>
          <m:mPr>
            <m:baseJc m:val="center"/>
            <m:rSp m:val="40"/>
            <m:mcs>
              <m:mc>
                <m:mcPr><m:mcJc m:val="left"/></m:mcPr>
              </m:mc>
              <m:mc>
                <m:count m:val="1"/>
                <m:mcPr><m:mcJc m:val="right"/></m:mcPr>
              </m:mc>
            </m:mcs>
          </m:mPr>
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
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\begin{array}{lr}a &amp; b \\\\[2pt] c &amp; d\\end{array}">\\begin{array}{lr}a &amp; b \\\\[2pt] c &amp; d\\end{array}</math-span></p>'
    assert result.warnings == []


def test_converts_omml_equation_array_properties_without_warnings() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:eqArr>
          <m:eqArrPr>
            <m:baseJc m:val="center"/>
            <m:rSp m:val="120"/>
            <m:rSpRule m:val="exact"/>
          </m:eqArrPr>
          <m:e><m:r><m:t>x&amp;=&amp;1</m:t></m:r></m:e>
          <m:e><m:r><m:t>y&amp;=&amp;2</m:t></m:r></m:e>
        </m:eqArr>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\begin{aligned}x&amp;=&amp;1 \\\\[6pt] y&amp;=&amp;2\\end{aligned}">\\begin{aligned}x&amp;=&amp;1 \\\\[6pt] y&amp;=&amp;2\\end{aligned}</math-span></p>'
    assert result.warnings == []


def test_converts_omml_box_and_border_box() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:box>
          <m:e><m:r><m:t>x+1</m:t></m:r></m:e>
        </m:box>
        <m:r><m:t>+</m:t></m:r>
        <m:borderBox>
          <m:e><m:r><m:t>y</m:t></m:r></m:e>
        </m:borderBox>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="x+1+\\boxed{y}">x+1+\\boxed{y}</math-span></p>'


def test_consumes_omml_box_and_border_box_properties_without_warnings() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:box>
          <m:boxPr>
            <m:aln m:val="center"/>
            <m:opEmu m:val="1"/>
            <m:diff m:val="1"/>
            <m:brk m:val="1"/>
          </m:boxPr>
          <m:e><m:r><m:t>x</m:t></m:r></m:e>
        </m:box>
        <m:r><m:t>+</m:t></m:r>
        <m:borderBox>
          <m:borderBoxPr>
            <m:hideTop m:val="1"/>
            <m:hideBot m:val="1"/>
          </m:borderBoxPr>
          <m:e><m:r><m:t>y</m:t></m:r></m:e>
        </m:borderBox>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="x+y">x+y</math-span></p>'
    assert result.warnings == []


def test_converts_omml_phantom() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:r><m:t>a+</m:t></m:r>
        <m:phant>
          <m:e><m:r><m:t>b</m:t></m:r></m:e>
        </m:phant>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="a+\\phantom{b}">a+\\phantom{b}</math-span></p>'


def test_converts_omml_phantom_properties() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:phant>
          <m:phantPr><m:show m:val="1"/></m:phantPr>
          <m:e><m:r><m:t>x</m:t></m:r></m:e>
        </m:phant>
        <m:r><m:t>+</m:t></m:r>
        <m:phant>
          <m:phantPr>
            <m:zeroWid m:val="1"/>
            <m:zeroAsc m:val="1"/>
          </m:phantPr>
          <m:e><m:r><m:t>y</m:t></m:r></m:e>
        </m:phant>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="x+\\vphantom{y}">x+\\vphantom{y}</math-span></p>'
    assert result.warnings == []


def test_converts_omml_pre_sub_superscript() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:sPre>
          <m:sub><m:r><m:t>i</m:t></m:r></m:sub>
          <m:sup><m:r><m:t>j</m:t></m:r></m:sup>
          <m:e><m:r><m:t>T</m:t></m:r></m:e>
        </m:sPre>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="{}_{i}^{j}T">{}_{i}^{j}T</math-span></p>'


def test_consumes_omml_script_properties_without_warnings() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:sSup>
          <m:sSupPr>
            <m:alnScr m:val="1"/>
            <m:ctrlPr><w:rPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/></m:ctrlPr>
          </m:sSupPr>
          <m:e><m:r><m:t>x</m:t></m:r></m:e>
          <m:sup><m:r><m:t>2</m:t></m:r></m:sup>
        </m:sSup>
        <m:r><m:t>+</m:t></m:r>
        <m:sSubSup>
          <m:sSubSupPr><m:alnScr m:val="1"/></m:sSubSupPr>
          <m:e><m:r><m:t>a</m:t></m:r></m:e>
          <m:sub><m:r><m:t>i</m:t></m:r></m:sub>
          <m:sup><m:r><m:t>j</m:t></m:r></m:sup>
        </m:sSubSup>
        <m:r><m:t>+</m:t></m:r>
        <m:sPre>
          <m:sPrePr><m:alnScr m:val="1"/></m:sPrePr>
          <m:sub><m:r><m:t>m</m:t></m:r></m:sub>
          <m:sup><m:r><m:t>n</m:t></m:r></m:sup>
          <m:e><m:r><m:t>T</m:t></m:r></m:e>
        </m:sPre>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="x^{2}+a_{i}^{j}+{}_{m}^{n}T">x^{2}+a_{i}^{j}+{}_{m}^{n}T</math-span></p>'
    assert result.warnings == []


def test_consumes_omml_property_subtrees_without_warnings() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:acc>
          <m:accPr>
            <m:chr m:val="^"/>
            <m:ctrlPr><w:rPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/></m:ctrlPr>
          </m:accPr>
          <m:e><m:r><m:t>x</m:t></m:r></m:e>
        </m:acc>
        <m:r><m:t>+</m:t></m:r>
        <m:bar>
          <m:barPr>
            <m:pos m:val="bot"/>
            <m:ctrlPr><w:rPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/></m:ctrlPr>
          </m:barPr>
          <m:e><m:r><m:t>y</m:t></m:r></m:e>
        </m:bar>
        <m:r><m:t>+</m:t></m:r>
        <m:d>
          <m:dPr>
            <m:begChr m:val="["/>
            <m:endChr m:val="]"/>
            <m:sepChr m:val="|"/>
            <m:grow m:val="0"/>
            <m:shp m:val="centered"/>
            <m:ctrlPr><w:rPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/></m:ctrlPr>
          </m:dPr>
          <m:e><m:r><m:t>a</m:t></m:r></m:e>
          <m:e><m:r><m:t>b</m:t></m:r></m:e>
        </m:d>
        <m:r><m:t>+</m:t></m:r>
        <m:groupChr>
          <m:groupChrPr>
            <m:pos m:val="bot"/>
            <m:chr m:val="⏟"/>
            <m:ctrlPr><w:rPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/></m:ctrlPr>
          </m:groupChrPr>
          <m:e><m:r><m:t>z</m:t></m:r></m:e>
        </m:groupChr>
        <m:r><m:t>+</m:t></m:r>
        <m:nary>
          <m:naryPr>
            <m:chr m:val="∑"/>
            <m:limLoc m:val="subSup"/>
            <m:grow m:val="1"/>
            <m:ctrlPr><w:rPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/></m:ctrlPr>
          </m:naryPr>
          <m:sub><m:r><m:t>k=1</m:t></m:r></m:sub>
          <m:sup><m:r><m:t>n</m:t></m:r></m:sup>
          <m:e><m:r><m:t>x_k</m:t></m:r></m:e>
        </m:nary>
        <m:r><m:t>+</m:t></m:r>
        <m:rad>
          <m:radPr>
            <m:degHide m:val="1"/>
            <m:ctrlPr><w:rPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/></m:ctrlPr>
          </m:radPr>
          <m:deg><m:r><m:t>3</m:t></m:r></m:deg>
          <m:e><m:r><m:t>w</m:t></m:r></m:e>
        </m:rad>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\hat{x}+\\underline{y}+[a|b]+\\underbrace{z}+\\sum\\nolimits_{k=1}^{n}x_k+\\sqrt{w}">\\hat{x}+\\underline{y}+[a|b]+\\underbrace{z}+\\sum\\nolimits_{k=1}^{n}x_k+\\sqrt{w}</math-span></p>'
    assert result.warnings == []


def test_consumes_ctrlpr_inside_math_containers_without_warnings() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
  <w:body>
    <w:p>
      <m:oMath>
        <m:func>
          <m:fName>
            <m:ctrlPr><w:rPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/></m:ctrlPr>
            <m:r><m:t>sin</m:t></m:r>
          </m:fName>
          <m:e><m:r><m:t>x</m:t></m:r></m:e>
        </m:func>
      </m:oMath>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<p><math-span data-latex="\\sinx">\\sinx</math-span></p>'
    assert result.warnings == []


def test_converts_basic_table() -> None:
    document_xml = """\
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
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == "<table><tr><td><p>A1</p></td><td><p>B1</p></td></tr><tr><td><p>A2</p></td><td><p>B2</p></td></tr></table>"


def test_converts_merged_table_with_math_cell() -> None:
    document_xml = """\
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
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == '<table><tr><td rowspan="2"><p>Top</p></td><td colspan="2"><p><math-span data-latex="\\frac{a}{b}">\\frac{a}{b}</math-span></p></td></tr><tr><td><p>Bottom</p></td><td><p>Right</p></td></tr></table>'


def test_converts_nested_lists_from_numbering_xml() -> None:
    document_xml = """\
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
"""
    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={
                "word/numbering.xml": _numbering_xml().encode("utf-8"),
            },
        )
    )

    assert result.html == "<ol><li>One<ul><li>Nested A</li><li>Nested B</li></ul></li><li>Two</li></ol>"


def test_preserves_lettered_list_styles_from_numbering_xml() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="7"/></w:numPr></w:pPr>
      <w:r><w:t>Alpha</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="1"/><w:numId w:val="7"/></w:numPr></w:pPr>
      <w:r><w:t>Nested alpha</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="1"/><w:numId w:val="7"/></w:numPr></w:pPr>
      <w:r><w:t>Nested beta</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="7"/></w:numPr></w:pPr>
      <w:r><w:t>Bravo</w:t></w:r>
    </w:p>
  </w:body>
</w:document>
"""
    numbering_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="7">
    <w:lvl w:ilvl="0">
      <w:numFmt w:val="upperLetter"/>
    </w:lvl>
    <w:lvl w:ilvl="1">
      <w:numFmt w:val="lowerLetter"/>
    </w:lvl>
  </w:abstractNum>
  <w:num w:numId="7">
    <w:abstractNumId w:val="7"/>
  </w:num>
</w:numbering>
"""
    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={"word/numbering.xml": numbering_xml.encode("utf-8")},
        )
    )

    assert result.html == '<ol type="A"><li>Alpha<ol type="a"><li>Nested alpha</li><li>Nested beta</li></ol></li><li>Bravo</li></ol>'


def test_converts_list_inside_table_cell() -> None:
    document_xml = """\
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
"""
    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={
                "word/numbering.xml": _numbering_xml().encode("utf-8"),
            },
        )
    )

    assert result.html == "<table><tr><td><ol><li>Cell item 1</li><li>Cell item 2</li></ol></td></tr></table>"


def test_nests_exam_choice_lists_under_question_items() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>
      <w:r><w:t>Question 1</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="2"/></w:numPr></w:pPr>
      <w:r><w:t>Choice A</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="2"/></w:numPr></w:pPr>
      <w:r><w:t>Choice B</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>
      <w:r><w:t>Question 2</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="3"/></w:numPr></w:pPr>
      <w:r><w:t>Choice C</w:t></w:r>
    </w:p>
    <w:p>
      <w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="3"/></w:numPr></w:pPr>
      <w:r><w:t>Choice D</w:t></w:r>
    </w:p>
  </w:body>
</w:document>
"""
    numbering_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="1">
    <w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/></w:lvl>
  </w:abstractNum>
  <w:abstractNum w:abstractNumId="2">
    <w:lvl w:ilvl="0"><w:numFmt w:val="upperLetter"/></w:lvl>
  </w:abstractNum>
  <w:abstractNum w:abstractNumId="3">
    <w:lvl w:ilvl="0"><w:numFmt w:val="upperLetter"/></w:lvl>
  </w:abstractNum>
  <w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>
  <w:num w:numId="2"><w:abstractNumId w:val="2"/></w:num>
  <w:num w:numId="3"><w:abstractNumId w:val="3"/></w:num>
</w:numbering>
"""
    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={"word/numbering.xml": numbering_xml.encode("utf-8")},
        )
    )

    assert result.html == '<ol><li>Question 1<ol type="A"><li>Choice A</li><li>Choice B</li></ol></li><li>Question 2<ol type="A"><li>Choice C</li><li>Choice D</li></ol></li></ol>'


def test_converts_inline_image_as_data_url() -> None:
    document_xml = """\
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
"""
    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={
                "word/_rels/document.xml.rels": _image_document_rels_xml().encode("utf-8"),
                "word/media/image1.png": _png_bytes(),
            },
        )
    )

    expected_src = f'data:image/png;base64,{base64.b64encode(_png_bytes()).decode("ascii")}'
    assert result.html == f'<p><img src="{expected_src}" alt="Inline image"></p>'
    assert result.meta["has_images"] is True
    assert len(result.assets) == 1
    assert result.assets[0].filename == "image1.png"


def test_uses_image_callback_when_requested() -> None:
    document_xml = """\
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
            <wp:docPr id="1" name="Picture 1" descr="Callback image"/>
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
"""

    def image_handler(data: bytes, filename: str, content_type: str) -> str:
        assert data == _png_bytes()
        assert filename == "image1.png"
        assert content_type == "image/png"
        return "/assets/image1.png"

    result = convert_docx(
        _build_docx(
            document_xml,
            extra_files={
                "word/_rels/document.xml.rels": _image_document_rels_xml().encode("utf-8"),
                "word/media/image1.png": _png_bytes(),
            },
        ),
        ConvertOptions(image_mode="callback", image_handler=image_handler),
    )

    assert result.html == '<p><img src="/assets/image1.png" alt="Callback image"></p>'
    assert result.assets[0].src == "/assets/image1.png"


def test_converts_inline_rect_shape_to_svg() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">
  <w:body>
    <w:p>
      <w:r>
        <w:drawing>
          <wp:inline>
            <wp:extent cx="190500" cy="95250"/>
            <wp:docPr id="1" name="Shape 1" descr="Blue box"/>
            <a:graphic>
              <a:graphicData>
                <wps:wsp>
                  <wps:spPr>
                    <a:xfrm>
                      <a:off x="0" y="0"/>
                      <a:ext cx="190500" cy="95250"/>
                    </a:xfrm>
                    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                    <a:solidFill><a:srgbClr val="336699"/></a:solidFill>
                    <a:ln w="12700"><a:solidFill><a:srgbClr val="000000"/></a:solidFill></a:ln>
                  </wps:spPr>
                </wps:wsp>
              </a:graphicData>
            </a:graphic>
          </wp:inline>
        </w:drawing>
      </w:r>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == (
        '<p><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 190500 95250" width="20" height="10"'
        ' role="img" aria-label="Blue box"><rect x="0" y="0" width="190500" height="95250"'
        ' fill="#336699" stroke="#000000" stroke-width="12700" /></svg></p>'
    )
    assert result.warnings == []
    assert result.meta["has_shapes"] is True


def test_converts_grouped_inline_shapes_to_single_svg() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
            xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">
  <w:body>
    <w:p>
      <w:r>
        <w:drawing>
          <wp:inline>
            <wp:extent cx="381000" cy="190500"/>
            <wp:docPr id="1" name="Group 1" descr="Grouped shapes"/>
            <a:graphic>
              <a:graphicData>
                <wpg:wgp>
                  <wpg:grpSpPr>
                    <a:xfrm>
                      <a:off x="0" y="0"/>
                      <a:ext cx="381000" cy="190500"/>
                    </a:xfrm>
                  </wpg:grpSpPr>
                  <wps:wsp>
                    <wps:spPr>
                      <a:xfrm>
                        <a:off x="0" y="0"/>
                        <a:ext cx="190500" cy="190500"/>
                      </a:xfrm>
                      <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                      <a:solidFill><a:srgbClr val="FF0000"/></a:solidFill>
                    </wps:spPr>
                  </wps:wsp>
                  <wps:wsp>
                    <wps:spPr>
                      <a:xfrm>
                        <a:off x="190500" y="0"/>
                        <a:ext cx="190500" cy="190500"/>
                      </a:xfrm>
                      <a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>
                      <a:noFill/>
                      <a:ln w="12700"><a:solidFill><a:srgbClr val="0000FF"/></a:solidFill></a:ln>
                    </wps:spPr>
                  </wps:wsp>
                </wpg:wgp>
              </a:graphicData>
            </a:graphic>
          </wp:inline>
        </w:drawing>
      </w:r>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == (
        '<p><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 381000 190500" width="40" height="20"'
        ' role="img" aria-label="Grouped shapes"><g><rect x="0" y="0" width="190500" height="190500"'
        ' fill="#FF0000" stroke="none" /><ellipse cx="285750.0" cy="95250.0" rx="95250.0" ry="95250.0"'
        ' fill="none" stroke="#0000FF" stroke-width="12700" /></g></svg></p>'
    )
    assert result.warnings == []


def test_ignores_floating_shapes_with_warning() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">
  <w:body>
    <w:p>
      <w:r>
        <w:drawing>
          <wp:anchor>
            <wp:extent cx="190500" cy="95250"/>
            <wp:docPr id="1" name="Shape 1" descr="Floating box"/>
            <a:graphic>
              <a:graphicData>
                <wps:wsp>
                  <wps:spPr>
                    <a:xfrm>
                      <a:off x="0" y="0"/>
                      <a:ext cx="190500" cy="95250"/>
                    </a:xfrm>
                    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                  </wps:spPr>
                </wps:wsp>
              </a:graphicData>
            </a:graphic>
          </wp:anchor>
        </w:drawing>
      </w:r>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == ""
    assert result.warnings == ["floating_shape_ignored"]


def test_warns_for_unsupported_inline_shape_presets() -> None:
    document_xml = """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">
  <w:body>
    <w:p>
      <w:r>
        <w:drawing>
          <wp:inline>
            <wp:extent cx="190500" cy="95250"/>
            <a:graphic>
              <a:graphicData>
                <wps:wsp>
                  <wps:spPr>
                    <a:xfrm>
                      <a:off x="0" y="0"/>
                      <a:ext cx="190500" cy="95250"/>
                    </a:xfrm>
                    <a:prstGeom prst="triangle"><a:avLst/></a:prstGeom>
                  </wps:spPr>
                </wps:wsp>
              </a:graphicData>
            </a:graphic>
          </wp:inline>
        </w:drawing>
      </w:r>
    </w:p>
  </w:body>
</w:document>
"""
    result = convert_docx(_build_docx(document_xml))

    assert result.html == ""
    assert result.warnings == ["inline_shape_unsupported:triangle"]


def _build_docx(document_xml: str, extra_files: dict[str, bytes] | None = None) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", _content_types_xml())
        archive.writestr("_rels/.rels", _root_rels_xml())
        archive.writestr("word/document.xml", document_xml)
        if extra_files:
            for name, content in extra_files.items():
                archive.writestr(name, content)
    return buffer.getvalue()


def _content_types_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>
"""


def _root_rels_xml() -> str:
    return """\
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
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
