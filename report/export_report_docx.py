# -*- coding: utf-8 -*-
r"""
export_report_docx.py (v3)
Xuất toàn bộ báo cáo CT250H tiếng Việt chuẩn CT239H-Guideline.docx:
- Kế thừa Trang Bìa tiếng Anh từ bao_cao_draft_vi/Bìa.docx (viền xanh, logo ĐHCT, Dr. Hồ Quang Thái, K49).
- 3 Section: Bìa (không số trang) -> Phần mở đầu (La Mã i, ii...) -> Chương 1..Phụ lục (Ả Rập 1, 2...).
- Lề chuẩn A4: Trái 3.0 cm, Phải 2.0 cm, Trên 2.0 cm, Dưới 2.0 cm (vùng chữ rộng đúng 16,0 cm = 9071 dxa).
- Khóa cứng font Arial (Heading 1-4) và Times New Roman (Normal, bảng, mã nội dòng) đen #000000.
- Bảng trắng đen học thuật khóa cứng tblLayout="fixed" rộng đúng 16,0 cm (Phương án A), chia tỷ lệ cột theo nội dung
  và chèn điểm ngắt dòng mềm sau '_', '/', '(' cho chuỗi định danh dài để không tràn lề trên WPS/Word.
- 6 công thức toán Word Equation gốc (OMML) đánh số theo chương (2.1)–(2.5) và (3.1) trong bảng ẩn 2 cột không viền.
- Nhúng đủ 12/12 ảnh thật (Hình 1.1, Hình 3.1–3.11) với tự co kích thước hợp lý (riêng 1.login.png rộng 8,0 cm).
- Trường tự cập nhật: MỤC LỤC (TOC 1-4), DANH MỤC BẢNG, DANH MỤC HÌNH ẢNH.
"""

import os
import re
import struct
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls


DRAFT_DIR = os.path.dirname(os.path.abspath(__file__))
BIA_DOCX = os.path.join(DRAFT_DIR, "template", "Bìa.docx")
OUT_DIR = os.path.join(DRAFT_DIR, "output")
OUT_DOCX = os.path.join(OUT_DIR, "Bao_cao_CT250H_Full_VI.docx")
OUT_DOCX_FALLBACK = os.path.join(OUT_DIR, "Bao_cao_CT250H_Full_VI_v2.docx")

BLACK = RGBColor(0x00, 0x00, 0x00)
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
CONTENT_WIDTH_DXA = 9071  # 16.00 cm = 21.0 - 3.0 - 2.0 cm


# =============================================================================
# Font & XML Helpers — Khóa cứng font, gỡ hoàn toàn theme font ẩn của Word/WPS
# =============================================================================
def lock_rPr_font(rPr, font_name: str, size_pt=None, bold=None, italic=None, color_hex="000000"):
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if qn(theme_attr) in rFonts.attrib:
            del rFonts.attrib[qn(theme_attr)]
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)

    if size_pt is not None:
        half_pts = str(int(round(size_pt * 2)))
        for tag in ("w:sz", "w:szCs"):
            el = rPr.find(qn(tag))
            if el is None:
                el = OxmlElement(tag)
                rPr.append(el)
            el.set(qn("w:val"), half_pts)

    if bold is not None:
        for tag in ("w:b", "w:bCs"):
            el = rPr.find(qn(tag))
            if el is None:
                el = OxmlElement(tag)
                rPr.append(el)
            el.set(qn("w:val"), "1" if bold else "0")

    if italic is not None:
        for tag in ("w:i", "w:iCs"):
            el = rPr.find(qn(tag))
            if el is None:
                el = OxmlElement(tag)
                rPr.append(el)
            el.set(qn("w:val"), "1" if italic else "0")

    if color_hex is not None:
        col = rPr.find(qn("w:color"))
        if col is None:
            col = OxmlElement("w:color")
            rPr.append(col)
        for attr in ("w:themeColor", "w:themeTint", "w:themeShade"):
            if qn(attr) in col.attrib:
                del col.attrib[qn(attr)]
        col.set(qn("w:val"), color_hex)


def lock_run(run, font_name: str, size_pt: float, bold=False, italic=False, color_hex="000000"):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = BLACK
    rPr = run._r.get_or_add_rPr()
    lock_rPr_font(rPr, font_name, size_pt, bold, italic, color_hex)


def lock_style(style, font_name: str, size_pt: float, bold=False, italic=False, color_hex="000000"):
    style.font.name = font_name
    style.font.size = Pt(size_pt)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = BLACK
    rPr = style._element.get_or_add_rPr()
    lock_rPr_font(rPr, font_name, size_pt, bold, italic, color_hex)


def patch_doc_defaults(doc: Document):
    styles_el = doc.styles.element
    docDefaults = styles_el.find(qn("w:docDefaults"))
    if docDefaults is None:
        docDefaults = OxmlElement("w:docDefaults")
        styles_el.insert(0, docDefaults)
    rPrDefault = docDefaults.find(qn("w:rPrDefault"))
    if rPrDefault is None:
        rPrDefault = OxmlElement("w:rPrDefault")
        docDefaults.insert(0, rPrDefault)
    rPr = rPrDefault.find(qn("w:rPr"))
    if rPr is None:
        rPr = OxmlElement("w:rPr")
        rPrDefault.append(rPr)
    lock_rPr_font(rPr, "Times New Roman", 13, bold=False, italic=False, color_hex="000000")


def enable_update_fields_on_open(doc: Document):
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)


def configure_section_a4(sec, left=3.0, right=2.0, top=2.0, bottom=2.0):
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(left)
    sec.right_margin = Cm(right)
    sec.top_margin = Cm(top)
    sec.bottom_margin = Cm(bottom)


def clear_section_borders(sec):
    bdr = sec._sectPr.find(qn("w:pgBorders"))
    if bdr is not None:
        sec._sectPr.remove(bdr)


def set_section_page_numbering(sec, fmt: str, start: int = 1):
    sectPr = sec._sectPr
    old = sectPr.find(qn("w:pgNumType"))
    if old is not None:
        sectPr.remove(old)
    pgNum = OxmlElement("w:pgNumType")
    pgNum.set(qn("w:fmt"), fmt)
    pgNum.set(qn("w:start"), str(start))
    sectPr.append(pgNum)

    footer = sec.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    r = p.add_run()
    lock_run(r, "Times New Roman", 12, bold=False, italic=False)
    fld1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instr = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fld2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fld3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    r._r.extend([fld1, instr, fld2, fld3])


def clear_section_footer(sec):
    old_pg = sec._sectPr.find(qn("w:pgNumType"))
    if old_pg is not None:
        sec._sectPr.remove(old_pg)
    footer = sec.footer
    footer.is_linked_to_previous = False
    for p in list(footer.paragraphs):
        p.text = ""


def add_field(paragraph, instruction: str):
    r = paragraph.add_run()
    lock_run(r, "Times New Roman", 12, bold=False, italic=False)
    fld1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instr = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls("w"), instruction))
    fld2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fld3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    r._r.extend([fld1, instr, fld2, fld3])


def set_cell_margins(cell, top=60, bottom=60, left=70, right=70):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcMar"))
    if old is not None:
        tcPr.remove(old)
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_width_dxa(cell, width_dxa: int):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcW"))
    if old is not None:
        tcPr.remove(old)
    tcW = OxmlElement("w:tcW")
    tcW.set(qn("w:w"), str(int(width_dxa)))
    tcW.set(qn("w:type"), "dxa")
    tcPr.insert(0, tcW)


def set_table_fixed_grid(table, col_widths_dxa: list):
    """Khóa cứng tblLayout='fixed', tổng bề rộng 16.0 cm (9071 dxa), tblGrid và tcW từng ô."""
    total_dxa = sum(col_widths_dxa)
    table.autofit = False
    tbl = table._tbl
    tblPr = tbl.tblPr

    for tag in ("w:tblW", "w:tblLayout"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)

    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    # Cập nhật <w:tblGrid>
    old_grid = tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        tbl.remove(old_grid)
    new_grid = OxmlElement("w:tblGrid")
    for w in col_widths_dxa:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(w)))
        new_grid.append(gc)
    tblPr.addnext(new_grid)

    # Khóa w:tcW cho từng ô trong tất cả các hàng
    for row in table.rows:
        for j, w in enumerate(col_widths_dxa):
            set_cell_width_dxa(row.cells[j], w)


def clear_cell_shading(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    for shd in list(tcPr.findall(qn("w:shd"))):
        tcPr.remove(shd)


def set_table_borders(table, color="000000", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_table_borderless(table):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_row_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))


# =============================================================================
# Native Word OMML Equations (<m:oMathPara>) trong bảng ẩn 2 cột không viền
# =============================================================================
def _mr(txt: str, italic: bool = True) -> str:
    sty = "" if italic else '<m:rPr><m:nor/></m:rPr>'
    w_i = "" if italic else '<w:i w:val="0"/>'
    esc = txt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (
        f'<m:r>{sty}'
        f'<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math" w:cs="Cambria Math"/>'
        f'{w_i}<w:sz w:val="26"/><w:szCs w:val="26"/><w:color w:val="000000"/></w:rPr>'
        f'<m:t xml:space="preserve">{esc}</m:t></m:r>'
    )


def _mfrac(num_xml: str, den_xml: str) -> str:
    return f'<m:f><m:num>{num_xml}</m:num><m:den>{den_xml}</m:den></m:f>'


def _msub(base_xml: str, sub_xml: str) -> str:
    return f'<m:sSub><m:e>{base_xml}</m:e><m:sub>{sub_xml}</m:sub></m:sSub>'


def _msup(base_xml: str, sup_xml: str) -> str:
    return f'<m:sSup><m:e>{base_xml}</m:e><m:sup>{sup_xml}</m:sup></m:sSup>'


def _macc(base_xml: str, chr_char: str = "\u0302") -> str:
    return f'<m:acc><m:accPr><m:chr m:val="{chr_char}"/></m:accPr><m:e>{base_xml}</m:e></m:acc>'


def build_omml_xml(latex_expr: str) -> str:
    s = latex_expr.strip()

    if r"\text{IoU}" in s:
        num = _mr("|", False) + _msub(_mr("B"), _mr("p")) + _mr(" ∩ ", False) + _msub(_mr("B"), _mr("gt")) + _mr("|", False)
        den = _mr("|", False) + _msub(_mr("B"), _mr("p")) + _mr(" ∪ ", False) + _msub(_mr("B"), _mr("gt")) + _mr("|", False)
        body = _mr("IoU = ", False) + _mfrac(num, den)

    elif r"\text{FNR}" in s:
        body = _mr("FNR = 1 − ", False) + _mr("R") + _mr(" = ", False) + _mfrac(_mr("FN", False), _mr("TP + FN", False))

    elif r"\text{FPR}_{\text{all}}" in s:
        lhs1 = _msub(_mr("FPR", False), _mr("all", False))
        f1 = _mfrac(_msub(_mr("N"), _mr("FP_img", False)), _msub(_mr("N"), _mr("neg", False)))
        lhs2 = _msub(_mr("FPR", False), _mr("RED", False))
        f2 = _mfrac(_msub(_mr("N"), _mr("FP_RED_img", False)), _msub(_mr("N"), _mr("neg", False)))
        body = (
            lhs1 + _mr(" = ", False) + f1 + _mr(" × 100%,     ", False)
            + lhs2 + _mr(" = ", False) + f2 + _mr(" × 100%", False)
        )

    elif r"\text{Precision}_{1:k}" in s:
        lhs = _msub(_mr("Precision", False), _mr("1:k", False))
        den = _mr("R") + _mr(" + ", False) + _mr("k") + _mr(" · ", False) + _mr("FPR", False)
        body = lhs + _mr(" = ", False) + _mfrac(_mr("R"), den)

    elif r"F_\beta" in s:
        lhs = _msub(_mr("F"), _mr("β")) + _mr("(", False) + _mr("c") + _mr(", ", False) + _mr("τ") + _mr(") = (1 + ", False) + _msup(_mr("β"), _mr("2", False)) + _mr(") · ", False)
        pc = _msub(_mr("P"), _mr("c")) + _mr("(", False) + _mr("τ") + _mr(")", False)
        rc = _msub(_mr("R"), _mr("c")) + _mr("(", False) + _mr("τ") + _mr(")", False)
        body = lhs + _mfrac(pc + _mr(" · ", False) + rc, _msup(_mr("β"), _mr("2", False)) + _mr(" ", False) + pc + _mr(" + ", False) + rc)

    elif r"\hat{Z}" in s:
        lhs = _msub(_macc(_mr("Z")), _mr("eff", False))
        num = (
            _mr("7,5 · ", False) + _msub(_mr("P"), _mr("org", False))
            + _mr(" + 13,5 · ", False) + _msub(_mr("P"), _mr("inorg", False))
            + _mr(" + 26,5 · ", False) + _msub(_mr("P"), _mr("metal", False))
        )
        body = lhs + _mr(" = ", False) + _mfrac(num, _mr("100", False))

    else:
        body = _mr(latex_to_unicode(s), italic=True)

    return (
        f'<m:oMathPara xmlns:m="{M_NS}" xmlns:w="{W_NS}">'
        f'  <m:oMath>{body}</m:oMath>'
        f'</m:oMathPara>'
    )


def add_omml_equation(doc: Document, latex_expr: str, eq_label: str = None):
    """Bảng ẩn 2 cột không viền khóa đúng 16,0 cm (14,0 cm Equation | 2,0 cm số công thức)."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borderless(tbl)
    set_table_fixed_grid(tbl, [7937, 1134])  # 14.0 cm + 2.0 cm = 9071 dxa (16.0 cm)
    set_row_cant_split(tbl.rows[0])

    for idx in (0, 1):
        cell = tbl.cell(0, idx)
        clear_cell_shading(cell)
        set_cell_margins(cell, top=35, bottom=35, left=30, right=30)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    p_eq = tbl.cell(0, 0).paragraphs[0]
    p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_eq.paragraph_format.first_line_indent = Cm(0)
    p_eq.paragraph_format.space_before = Pt(3)
    p_eq.paragraph_format.space_after = Pt(3)
    p_eq._p.append(parse_xml(build_omml_xml(latex_expr)))

    p_num = tbl.cell(0, 1).paragraphs[0]
    p_num.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_num.paragraph_format.first_line_indent = Cm(0)
    p_num.paragraph_format.space_before = Pt(3)
    p_num.paragraph_format.space_after = Pt(3)
    if eq_label:
        r_num = p_num.add_run(eq_label)
        lock_run(r_num, "Times New Roman", 13.0, bold=False, italic=False)

    sp = doc.add_paragraph()
    sp.paragraph_format.first_line_indent = Cm(0)
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(2)


# =============================================================================
# Inline Markdown & Soft-break Helper cho bảng (tránh tràn lề trên WPS/Word)
# =============================================================================
def latex_to_unicode(expr: str) -> str:
    s = expr.strip()
    s = s.replace(r"\hat{Z}_{\text{eff}}", "Ẑ_eff").replace(r"\hat{Z}", "Ẑ")
    s = s.replace(r"\%", "%").replace(r"\_", "_")
    for _ in range(5):
        s = re.sub(r"\\text\{([^{}]+)\}", r"\1", s)
        s = re.sub(r"_\{([^{}]+)\}", r"_\1", s)
        s = re.sub(r"\^\{([^{}]+)\}", r"^\1", s)
    for _ in range(5):
        m = re.search(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", s)
        if not m:
            break
        num, den = m.group(1).strip(), m.group(2).strip()
        num_s = f"({num})" if (" " in num or "+" in num or "-" in num) else num
        den_s = f"({den})" if (" " in den or "+" in den or "-" in den) else den
        s = s[:m.start()] + f"{num_s} / {den_s}" + s[m.end():]
    repl = {
        r"\beta": "β",
        r"\tau": "τ",
        r"\sigma": "σ",
        r"\times": "×",
        r"\cdot": "·",
        r"\ge": "≥",
        r"\le": "≤",
        r"\in": "∈",
        r"\cap": "∩",
        r"\cup": "∪",
        r"\dots": "…",
        r"\qquad": "     ",
        r"\quad": "   ",
        r"\{": "{",
        r"\}": "}",
        "^2": "²",
        "^*": "*",
    }
    for k, v in repl.items():
        s = s.replace(k, v)
    return s


def clean_md_links(text: str) -> str:
    def _rep(m):
        lbl, url = m.group(1), m.group(2)
        if url.startswith("http"):
            return lbl if (lbl in url or lbl.startswith("10.")) else f"{lbl}, {url}"
        return lbl
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _rep, text)


def insert_soft_breaks(txt: str) -> str:
    """Chèn Zero-Width Space sau '_', '/', '(', ',' trong các token dài (>=14 ký tự liền) để bảng tự xuống dòng."""
    def _brk(m):
        tok = m.group(0)
        if len(tok) < 14:
            return tok
        return re.sub(r"([_/(,])", lambda mm: mm.group(1) + "\u200b", tok)
    return re.sub(r"\S{14,}", _brk, txt)


def add_formatted_runs(p, text: str, base_font="Times New Roman", base_size=13.0, force_bold=False, soft_break=False):
    text = clean_md_links(text).replace("<br>", "\n")
    token_pat = re.compile(r"(\*\*\*.*?\*\*\*|\*\*.*?\*\*|\*[^*\n]+?\*|`[^`\n]+?`|\$[^$\n]+?\$|\n)")
    pos = 0

    def _emit(s_txt: str, bld: bool, itl: bool):
        if soft_break:
            s_txt = insert_soft_breaks(s_txt)
        r = p.add_run(s_txt)
        lock_run(r, base_font, base_size, bold=bld, italic=itl)

    for m in token_pat.finditer(text):
        if m.start() > pos:
            _emit(text[pos:m.start()], force_bold, False)
        tok = m.group(0)
        if tok == "\n":
            p.add_run().add_break()
        elif tok.startswith("***") and tok.endswith("***"):
            _emit(tok[3:-3], True, True)
        elif tok.startswith("**") and tok.endswith("**"):
            inner = tok[2:-2]
            if "$" in inner or "`" in inner:
                add_formatted_runs(p, inner, base_font, base_size, force_bold=True, soft_break=soft_break)
            else:
                _emit(inner, True, False)
        elif tok.startswith("*") and tok.endswith("*"):
            _emit(tok[1:-1], force_bold, True)
        elif tok.startswith("`") and tok.endswith("`"):
            _emit(tok[1:-1], force_bold, False)
        elif tok.startswith("$") and tok.endswith("$"):
            _emit(latex_to_unicode(tok[1:-1]), force_bold, True)
        pos = m.end()

    if pos < len(text):
        _emit(text[pos:], force_bold, False)


# =============================================================================
# Bảng trắng đen học thuật khóa cứng 16,0 cm (Phương án A — không tràn lề)
# =============================================================================
def compute_col_widths_dxa(header: list, body: list, total_dxa: int = CONTENT_WIDTH_DXA) -> list:
    ncols = len(header)
    if ncols == 1:
        return [total_dxa]

    def _plain_len(s: str) -> int:
        return len(re.sub(r"[*`$]", "", s).strip())

    weights = []
    for j in range(ncols):
        hlen = _plain_len(header[j])
        blens = sorted([_plain_len(r[j]) if j < len(r) else 0 for r in body])
        p80 = blens[int(0.8 * (len(blens) - 1))] if blens else 0
        # Ưu tiên cột mô tả dài nhưng giữ đủ chỗ cho tiêu đề và số liệu ngắn
        eff = max(min(hlen, 24) * 1.15, p80, 4.0)
        weights.append(eff ** 0.62)

    min_dxa = 580 if ncols >= 10 else (740 if ncols >= 7 else (920 if ncols >= 5 else 1100))
    if min_dxa * ncols > total_dxa * 0.85:
        min_dxa = int(total_dxa * 0.7 / ncols)

    rem_dxa = total_dxa - min_dxa * ncols
    w_sum = sum(weights) or 1.0
    widths = [min_dxa + int(round(rem_dxa * (w / w_sum))) for w in weights]
    # Khớp tổng chính xác tuyệt đối bằng total_dxa
    diff = total_dxa - sum(widths)
    widths[widths.index(max(widths))] += diff
    return widths


def add_md_table(doc: Document, rows_raw: list):
    parsed = []
    for ln in rows_raw:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        parsed.append(cells)
    if len(parsed) < 2:
        return
    header = parsed[0]
    body = [r for r in parsed[2:] if any(c.strip() for c in r)]
    ncols = len(header)

    tbl = doc.add_table(rows=1 + len(body), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, color="000000", sz="4", val="single")

    col_widths = compute_col_widths_dxa(header, body, CONTENT_WIDTH_DXA)
    set_table_fixed_grid(tbl, col_widths)

    if ncols >= 10:
        fs, pad_lr, pad_tb = 8.5, 36, 45
    elif ncols >= 7:
        fs, pad_lr, pad_tb = 9.5, 48, 50
    elif ncols >= 5:
        fs, pad_lr, pad_tb = 10.5, 58, 55
    else:
        fs, pad_lr, pad_tb = 11.5, 70, 60

    # Hàng tiêu đề
    hdr_row = tbl.rows[0]
    set_row_header(hdr_row)
    set_row_cant_split(hdr_row)
    for j, htxt in enumerate(header):
        cell = hdr_row.cells[j]
        clear_cell_shading(cell)
        set_cell_margins(cell, top=pad_tb, bottom=pad_tb, left=pad_lr, right=pad_lr)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.08
        add_formatted_runs(p, htxt, base_font="Times New Roman", base_size=fs, force_bold=True, soft_break=True)

    # Các hàng dữ liệu
    for i, rdata in enumerate(body):
        row = tbl.rows[i + 1]
        set_row_cant_split(row)
        for j in range(ncols):
            val = rdata[j] if j < len(rdata) else ""
            cell = row.cells[j]
            clear_cell_shading(cell)
            set_cell_margins(cell, top=pad_tb, bottom=pad_tb, left=pad_lr, right=pad_lr)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.1
            plain = re.sub(r"[*`]", "", val).strip()
            is_short = len(plain) <= 16 and j > 0
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_short or (j == 0 and len(plain) <= 7)) else WD_ALIGN_PARAGRAPH.LEFT
            add_formatted_runs(p, val, base_font="Times New Roman", base_size=fs, force_bold=False, soft_break=True)

    sp = doc.add_paragraph()
    sp.paragraph_format.first_line_indent = Cm(0)
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def get_png_dimensions(path: str):
    """Đọc kích thước (width, height) từ phần đầu tệp PNG mà không cần thư viện ngoài."""
    with open(path, "rb") as f:
        hdr = f.read(24)
        if hdr[:8] == b"\x89PNG\r\n\x1a\n" and hdr[12:16] == b"IHDR":
            w, h = struct.unpack(">II", hdr[16:24])
            return w, h
    return None, None


def add_smart_picture(doc: Document, abs_img: str):
    base = os.path.basename(abs_img).lower()
    max_w_cm = 8.2 if "login" in base else 15.6
    max_h_cm = 20.5

    w_px, h_px = get_png_dimensions(abs_img)
    target_w_cm = max_w_cm
    if w_px and h_px and w_px > 0:
        est_h = target_w_cm * (h_px / w_px)
        if est_h > max_h_cm:
            target_w_cm = max_h_cm * (w_px / h_px)

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(abs_img, width=Cm(round(target_w_cm, 2)))


# =============================================================================
# Khởi tạo tài liệu từ Bìa.docx & Cấu hình Style chuẩn CT239H-Guideline.docx
# =============================================================================
def init_from_cover_template() -> Document:
    doc = Document(BIA_DOCX)
    enable_update_fields_on_open(doc)

    for p in doc.paragraphs:
        p.paragraph_format.first_line_indent = Cm(0)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    cp.paragraph_format.first_line_indent = Cm(0)

    def set_single_run_text(p, new_text, font_name="Times New Roman", size_pt=16.0, bold=True):
        if p.runs:
            p.runs[0].text = new_text
            for extra in p.runs[1:]:
                extra.text = ""
            lock_run(p.runs[0], font_name, size_pt, bold=bold, italic=False)
        else:
            r = p.add_run(new_text)
            lock_run(r, font_name, size_pt, bold=bold, italic=False)

    set_single_run_text(doc.paragraphs[12], "SOFTWARE DEVELOPMENT PROJECT", "Times New Roman", 16.0, bold=True)
    set_single_run_text(doc.paragraphs[13], "CT250H", "Times New Roman", 16.0, bold=True)
    set_single_run_text(doc.paragraphs[14], "Project", "Times New Roman", 16.0, bold=True)
    set_single_run_text(
        doc.paragraphs[15],
        "BUILDING A DEEP LEARNING-BASED ASSISTANT APPLICATION FOR PROHIBITED ITEM DETECTION IN AVIATION SECURITY X-RAY IMAGERY (SECURESCAN AI)",
        "Times New Roman",
        15.0,
        bold=True,
    )
    set_single_run_text(doc.paragraphs[19], "Can Tho, 2026", "Times New Roman", 13.0, bold=False)

    t_cov = doc.tables[0]
    set_single_run_text(t_cov.cell(0, 0).paragraphs[0], "Students:", "Times New Roman", 12.0, bold=False)
    set_single_run_text(t_cov.cell(0, 1).paragraphs[0], "Instructor:", "Times New Roman", 12.0, bold=False)

    c_stu = t_cov.cell(1, 0)
    students = [
        "Nguyen Thi Ngoc Tran, B2303900, K49",
        "Nguyen Thi Ngoc Quy, B2303898, K49",
        "Tran Thi Thao Nguyen, B2303886, K49",
    ]
    set_single_run_text(c_stu.paragraphs[0], students[0], "Times New Roman", 12.0, bold=True)
    c_stu.paragraphs[0].paragraph_format.space_after = Pt(2)
    for st in students[1:]:
        p_st = c_stu.add_paragraph()
        p_st.paragraph_format.first_line_indent = Cm(0)
        p_st.paragraph_format.space_before = Pt(0)
        p_st.paragraph_format.space_after = Pt(2)
        r_st = p_st.add_run(st)
        lock_run(r_st, "Times New Roman", 12.0, bold=True, italic=False)

    set_single_run_text(t_cov.cell(1, 1).paragraphs[0], "Dr. Hồ Quang Thái", "Times New Roman", 12.0, bold=True)

    if len(doc.paragraphs) > 20:
        p_last = doc.paragraphs[20]
        if not p_last.text.strip():
            p_last._element.getparent().remove(p_last._element)

    configure_section_a4(doc.sections[0], left=3.0, right=2.0, top=2.0, bottom=2.0)
    clear_section_footer(doc.sections[0])

    configure_section_a4(doc.sections[1], left=3.0, right=2.0, top=2.0, bottom=2.0)
    clear_section_borders(doc.sections[1])
    set_section_page_numbering(doc.sections[1], fmt="lowerRoman", start=1)

    patch_doc_defaults(doc)

    normal = doc.styles["Normal"]
    lock_style(normal, "Times New Roman", 13.0, bold=False, italic=False)
    normal.paragraph_format.line_spacing = 1.3
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    h1 = doc.styles["Heading 1"]
    lock_style(h1, "Arial", 14.0, bold=True, italic=False)
    h1.paragraph_format.first_line_indent = Cm(0)
    h1.paragraph_format.space_before = Pt(6)
    h1.paragraph_format.space_after = Pt(10)
    h1.paragraph_format.keep_with_next = True

    h2 = doc.styles["Heading 2"]
    lock_style(h2, "Arial", 13.0, bold=True, italic=False)
    h2.paragraph_format.first_line_indent = Cm(0)
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(6)
    h2.paragraph_format.keep_with_next = True

    h3 = doc.styles["Heading 3"]
    lock_style(h3, "Arial", 13.0, bold=True, italic=True)
    h3.paragraph_format.first_line_indent = Cm(0)
    h3.paragraph_format.space_before = Pt(10)
    h3.paragraph_format.space_after = Pt(4)
    h3.paragraph_format.keep_with_next = True

    h4 = doc.styles["Heading 4"]
    lock_style(h4, "Arial", 13.0, bold=False, italic=True)
    h4.paragraph_format.first_line_indent = Cm(0)
    h4.paragraph_format.space_before = Pt(8)
    h4.paragraph_format.space_after = Pt(4)
    h4.paragraph_format.keep_with_next = True

    for cname, align_val in (("CaptionBang", WD_ALIGN_PARAGRAPH.LEFT), ("CaptionHinh", WD_ALIGN_PARAGRAPH.CENTER)):
        if cname not in doc.styles:
            st = doc.styles.add_style(cname, WD_STYLE_TYPE.PARAGRAPH)
            st.base_style = normal
            lock_style(st, "Times New Roman", 12.0, bold=False, italic=False)
            st.paragraph_format.alignment = align_val
            st.paragraph_format.first_line_indent = Cm(0)
            st.paragraph_format.line_spacing = 1.15

    return doc


def add_heading_strict(doc: Document, text: str, level: int):
    htxt = text.upper() if level in (1, 2) else text
    p = doc.add_heading("", level=level)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(htxt)
    if level == 1:
        lock_run(r, "Arial", 14.0, bold=True, italic=False)
    elif level == 2:
        lock_run(r, "Arial", 13.0, bold=True, italic=False)
    elif level == 3:
        lock_run(r, "Arial", 13.0, bold=True, italic=True)
    else:
        lock_run(r, "Arial", 13.0, bold=False, italic=True)
    return p


# =============================================================================
# Bộ chuyển đổi Markdown -> Word
# =============================================================================
def render_markdown_section(
    doc: Document,
    md_text: str,
    page_break_on_h1: bool = True,
    stop_at_chapter_refs: bool = True,
    is_reference_section: bool = False,
    chapter_num: int = None,
):
    lines = md_text.splitlines()
    i = 0
    n = len(lines)
    eq_idx = 0

    while i < n:
        ln = lines[i]
        stripped = ln.strip()

        if stop_at_chapter_refs and stripped.startswith("### Tài liệu tham khảo được trích dẫn trong Chương"):
            break

        if stripped == "---" or stripped == "":
            i += 1
            continue

        if stripped.startswith("> **Ghi chú"):
            i += 1
            while i < n and lines[i].strip().startswith(">"):
                i += 1
            continue

        # Khối mã
        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(1.27)
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run("\n".join(code_lines))
            lock_run(r, "Times New Roman", 12.0, bold=False, italic=False)
            continue

        # Công thức toán khối $$ ... $$ -> Word Equation gốc (OMML) + đánh số theo chương
        if stripped.startswith("$$"):
            if stripped.endswith("$$") and len(stripped) > 4:
                expr = stripped[2:-2]
                i += 1
            else:
                buf = [stripped[2:]]
                i += 1
                while i < n and "$$" not in lines[i]:
                    buf.append(lines[i].strip())
                    i += 1
                if i < n:
                    buf.append(lines[i].strip().replace("$$", ""))
                    i += 1
                expr = " ".join(buf)
            eq_idx += 1
            eq_label = f"({chapter_num}.{eq_idx})" if chapter_num is not None else f"({eq_idx})"
            add_omml_equation(doc, expr, eq_label=eq_label)
            continue

        # Hình ảnh Markdown ![alt](path) — hỗ trợ cả tên tệp có khoảng trắng & dấu tiếng Việt
        img_m = re.match(r"^!\[([^\]]*)\]\((.+)\)$", stripped)
        if img_m:
            rel_img = img_m.group(2).strip()
            abs_img = os.path.join(DRAFT_DIR, rel_img.replace("/", os.sep))
            if os.path.isfile(abs_img):
                add_smart_picture(doc, abs_img)
            else:
                raise FileNotFoundError(f"Không tìm thấy ảnh: {abs_img}")
            i += 1
            continue

        # Bảng Markdown
        if stripped.startswith("|") and i + 1 < n and lines[i + 1].strip().startswith("|"):
            t_lines = []
            while i < n and lines[i].strip().startswith("|"):
                t_lines.append(lines[i])
                i += 1
            add_md_table(doc, t_lines)
            continue

        # Blockquote > -> văn xuôi thụt đầu dòng chuẩn
        if stripped.startswith(">"):
            q_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Cm(1.27)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(4)
            add_formatted_runs(p, " ".join(q_lines), base_font="Times New Roman", base_size=13.0)
            continue

        # Headings 1..4
        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            htxt = re.sub(r"\*([^*]+)\*", r"\1", hm.group(2).strip()).replace("`", "")
            htxt = latex_to_unicode(htxt.replace("$", ""))
            if lvl == 1 and page_break_on_h1:
                doc.add_page_break()
            add_heading_strict(doc, htxt, level=lvl)
            i += 1
            continue

        # Chú thích Bảng / Hình (**Bảng X.Y:** hoặc **Hình X.Y:**)
        if stripped.startswith("**Bảng ") or stripped.startswith("**Hình "):
            is_fig = stripped.startswith("**Hình ")
            p = doc.add_paragraph(style="CaptionHinh" if is_fig else "CaptionBang")
            p.paragraph_format.space_before = Pt(3 if is_fig else 8)
            p.paragraph_format.space_after = Pt(6 if is_fig else 3)
            if not is_fig:
                p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, stripped, base_font="Times New Roman", base_size=12.0)
            i += 1
            continue

        # Tài liệu tham khảo IEEE (**[1]** .. **[19]**)
        if is_reference_section and re.match(r"^\*\*\[\d+\]\*\*", stripped):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(0.95)
            p.paragraph_format.first_line_indent = Cm(-0.95)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(4)
            add_formatted_runs(p, stripped, base_font="Times New Roman", base_size=13.0)
            i += 1
            continue

        # Đoạn văn xuôi chuẩn -> thụt đầu dòng 1.27 cm
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Cm(1.27)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        add_formatted_runs(p, stripped, base_font="Times New Roman", base_size=13.0)
        i += 1


def extract_subpart(md_text: str, start_heading: str, end_heading: str = None) -> str:
    idx1 = md_text.find(start_heading)
    if idx1 == -1:
        return ""
    if end_heading:
        idx2 = md_text.find(end_heading, idx1 + len(start_heading))
        return md_text[idx1:idx2].strip() if idx2 != -1 else md_text[idx1:].strip()
    return md_text[idx1:].strip()


def add_auto_list_page(doc: Document, title: str, field_instr: str, tip_text: str, page_break_after: bool = True):
    add_heading_strict(doc, title, level=1)
    p_tip = doc.add_paragraph()
    p_tip.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tip.paragraph_format.first_line_indent = Cm(0)
    p_tip.paragraph_format.space_after = Pt(4)
    r_tip = p_tip.add_run(tip_text)
    lock_run(r_tip, "Times New Roman", 11.0, bold=False, italic=True)

    p_fld = doc.add_paragraph()
    p_fld.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_fld.paragraph_format.first_line_indent = Cm(0)
    add_field(p_fld, field_instr)

    if page_break_after:
        doc.add_page_break()


def main():
    doc = init_from_cover_template()
    front_app = open(os.path.join(DRAFT_DIR, "PHAN_MO_DAU_VA_PHU_LUC.md"), encoding="utf-8").read()

    # SECTION 1: PHẦN MỞ ĐẦU (số trang La Mã i, ii, iii...)
    abs_md = extract_subpart(front_app, "## TÓM TẮT", "## DANH MỤC TỪ VIẾT TẮT")
    abs_md = re.sub(r"^## TÓM TẮT[^\n]*", "# TÓM TẮT", abs_md, count=1)
    render_markdown_section(doc, abs_md, page_break_on_h1=False, stop_at_chapter_refs=False)
    doc.add_page_break()

    add_auto_list_page(
        doc, "MỤC LỤC", 'TOC \\o "1-4" \\h \\z \\u',
        "[Nhấp chuột phải vào vùng bên dưới và chọn Update Field (hoặc Ctrl+A rồi F9) để cập nhật tự động Mục lục 4 cấp]",
        page_break_after=True,
    )
    add_auto_list_page(
        doc, "DANH MỤC BẢNG", 'TOC \\h \\z \\t "CaptionBang,1"',
        "[Nhấp chuột phải vào vùng bên dưới và chọn Update Field (hoặc Ctrl+A rồi F9) để cập nhật tự động Danh mục Bảng]",
        page_break_after=True,
    )
    add_auto_list_page(
        doc, "DANH MỤC HÌNH ẢNH", 'TOC \\h \\z \\t "CaptionHinh,1"',
        "[Nhấp chuột phải vào vùng bên dưới và chọn Update Field (hoặc Ctrl+A rồi F9) để cập nhật tự động Danh mục Hình ảnh]",
        page_break_after=True,
    )

    abbr_md = extract_subpart(front_app, "## DANH MỤC TỪ VIẾT TẮT", "## PHỤ LỤC A")
    abbr_md = re.sub(r"^## DANH MỤC TỪ VIẾT TẮT[^\n]*", "# DANH MỤC TỪ VIẾT TẮT", abbr_md, count=1)
    render_markdown_section(doc, abbr_md, page_break_on_h1=False, stop_at_chapter_refs=False)

    # SECTION 2: NỘI DUNG CHÍNH CHƯƠNG 1–4, TÀI LIỆU THAM KHẢO, PHỤ LỤC (1, 2, 3...)
    sec_body = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section_a4(sec_body, left=3.0, right=2.0, top=2.0, bottom=2.0)
    clear_section_borders(sec_body)
    set_section_page_numbering(sec_body, fmt="decimal", start=1)

    chapters = [
        ("CHUONG_1_GIOI_THIEU.md", False, 1),
        ("CHUONG_2_CO_SO_LY_THUYET.md", True, 2),
        ("CHUONG_3_KET_QUA_UNG_DUNG.md", True, 3),
        ("CHUONG_4_KET_LUAN.md", True, 4),
    ]
    for fname, brk, ch_num in chapters:
        md_txt = open(os.path.join(DRAFT_DIR, fname), encoding="utf-8").read()
        render_markdown_section(doc, md_txt, page_break_on_h1=brk, stop_at_chapter_refs=True, chapter_num=ch_num)

    refs_md = open(os.path.join(DRAFT_DIR, "TAI_LIEU_THAM_KHAO_IEEE.md"), encoding="utf-8").read()
    refs_md = re.sub(r"^# TÀI LIỆU THAM KHẢO[^\n]*", "# TÀI LIỆU THAM KHẢO", refs_md, count=1)
    refs_md = refs_md.replace("### Danh mục đầy đủ chuẩn IEEE (19 nguồn)", "")
    render_markdown_section(doc, refs_md, page_break_on_h1=True, stop_at_chapter_refs=False, is_reference_section=True)

    app_md = extract_subpart(front_app, "## PHỤ LỤC A")
    app_md = app_md.replace("## PHỤ LỤC A:", "# PHỤ LỤC A:")
    app_md = app_md.replace("## PHỤ LỤC B:", "# PHỤ LỤC B:")
    app_md = app_md.replace("## PHỤ LỤC C:", "# PHỤ LỤC C:")
    render_markdown_section(doc, app_md, page_break_on_h1=True, stop_at_chapter_refs=False)

    os.makedirs(OUT_DIR, exist_ok=True)
    saved_path = OUT_DOCX
    try:
        doc.save(OUT_DOCX)
    except PermissionError:
        saved_path = OUT_DOCX_FALLBACK
        doc.save(saved_path)
        print(f"WARN: {OUT_DOCX} đang bị khóa (đang mở), đã lưu sang: {saved_path}")

    print(f"SAVED: {saved_path} ({os.path.getsize(saved_path)/1024:.1f} KB)")

    # =========================================================================
    # TỰ KIỂM CHỨNG TOÀN DIỆN TỆP WORD VỪA XUẤT
    # =========================================================================
    vd = Document(saved_path)
    xml_body = vd.element.body
    omml_count = len(xml_body.findall(f".//{{{M_NS}}}oMathPara"))
    shd_fills = [
        el.get(qn("w:fill"))
        for el in xml_body.findall(".//" + qn("w:tbl") + "//" + qn("w:shd"))
        if el.get(qn("w:fill")) not in (None, "", "auto", "FFFFFF", "ffffff")
    ]
    consolas_runs = [
        el.get(qn("w:ascii"))
        for el in xml_body.findall(".//" + qn("w:rFonts"))
        if el.get(qn("w:ascii")) in ("Consolas", "Calibri")
    ]
    bullet_paras = [p.text[:60] for p in vd.paragraphs if p.text.lstrip().startswith(("• ", "◦ ", "- "))]
    raw_latex = [p.text[:60] for p in vd.paragraphs if "\\frac" in p.text or "$$" in p.text]
    placeholders = [t.cell(0, 0).text[:40] for t in vd.tables if "[KHUNG CHÈN" in t.cell(0, 0).text]
    cap_bang = [p.text for p in vd.paragraphs if p.style.name == "CaptionBang"]
    cap_hinh = [p.text for p in vd.paragraphs if p.style.name == "CaptionHinh"]
    eq_nums = [
        t.cell(0, 1).text.strip()
        for t in vd.tables
        if len(t.rows) == 1 and len(t.columns) == 2 and re.match(r"^\(\d+\.\d+\)$", t.cell(0, 1).text.strip())
    ]

    # Kiểm tra toàn bộ bảng nội dung (bỏ qua Table[0] của Bìa.docx) đã khóa fixed = 9071 dxa
    non_fixed_tables = []
    for ti, t in enumerate(vd.tables[1:], start=1):
        tblPr = t._tbl.tblPr
        lay = tblPr.find(qn("w:tblLayout"))
        tw = tblPr.find(qn("w:tblW"))
        if lay is None or lay.get(qn("w:type")) != "fixed" or tw is None or int(tw.get(qn("w:w"))) != CONTENT_WIDTH_DXA:
            non_fixed_tables.append(ti)

    sec_info = []
    for idx, sc in enumerate(vd.sections):
        has_bdr = sc._sectPr.find(qn("w:pgBorders")) is not None
        pgn = sc._sectPr.find(qn("w:pgNumType"))
        fmt = pgn.get(qn("w:fmt")) if pgn is not None else "none"
        sec_info.append(f"Sec{idx}({sc.page_width.cm:.1f}x{sc.page_height.cm:.1f},L={sc.left_margin.cm:.1f},bdr={has_bdr},pg={fmt})")

    indented_prose = sum(
        1 for p in vd.paragraphs
        if p.style.name == "Normal"
        and p.paragraph_format.first_line_indent is not None
        and abs(p.paragraph_format.first_line_indent.cm - 1.27) < 0.05
    )

    print("SECTIONS:", " | ".join(sec_info))
    print(f"STATS: paragraphs={len(vd.paragraphs)}, tables={len(vd.tables)}, images={len(vd.inline_shapes)}, omml_equations={omml_count}")
    print(f"CAPTIONS: CaptionBang={len(cap_bang)}, CaptionHinh={len(cap_hinh)}")
    print(f"EQUATION LABELS: {eq_nums}")
    print(f"CHECKS: colored_fills={len(shd_fills)}, consolas_calibri={len(consolas_runs)}, bullets={len(bullet_paras)}, raw_latex={len(raw_latex)}, placeholders={len(placeholders)}, non_fixed_tables={len(non_fixed_tables)}, indented_prose={indented_prose}")

    assert len(vd.sections) == 3
    assert len(shd_fills) == 0
    assert len(consolas_runs) == 0
    assert len(bullet_paras) == 0
    assert len(raw_latex) == 0
    assert len(placeholders) == 0
    assert len(non_fixed_tables) == 0, f"Tables not fixed 16cm: {non_fixed_tables}"
    assert omml_count == 6
    assert eq_nums == ["(2.1)", "(2.2)", "(2.3)", "(2.4)", "(2.5)", "(3.1)"]
    assert len(vd.inline_shapes) == 12, f"Expected 12 embedded images (1.1 + 3.1..3.11), got {len(vd.inline_shapes)}"
    assert len(cap_hinh) == 12, f"Expected 12 figure captions, got {len(cap_hinh)}"
    assert len(cap_bang) == 19, f"Expected 19 table captions, got {len(cap_bang)}"
    print("DOCX_V3_VERIFIED_OK")


if __name__ == "__main__":
    main()
