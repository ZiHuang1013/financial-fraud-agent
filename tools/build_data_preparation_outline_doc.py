from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "金融诈骗转账前场景数据整理总纲.md"
OUTPUT = ROOT / "docs" / "金融诈骗转账前场景数据整理总纲.docx"

BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
MUTED = RGBColor(95, 99, 104)
LIGHT_BLUE = "E8EEF5"
LIGHT_GRAY = "F2F4F7"


def set_font(run, size=11, bold=False, color=None, name="Microsoft YaHei"):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Calibri")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Calibri")
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_width(cell, dxa):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(dxa))
    tc_w.set(qn("w:type"), "dxa")


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("第 ")
    set_font(run, 9, color=MUTED)
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.extend([fld_char1, instr, fld_char2])
    end = paragraph.add_run(" 页")
    set_font(end, 9, color=MUTED)


def configure(doc):
    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11)
    sec.top_margin = sec.bottom_margin = Inches(0.82)
    sec.left_margin = sec.right_margin = Inches(0.9)
    sec.header_distance = sec.footer_distance = Inches(0.38)

    normal = doc.styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.22

    for style_name, size, color, before, after in (
        ("Heading 1", 16, BLUE, 15, 7),
        ("Heading 2", 13, BLUE, 11, 5),
        ("Heading 3", 11.5, DARK_BLUE, 8, 4),
    ):
        style = doc.styles[style_name]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    header = sec.header.paragraphs[0]
    header.text = "金融诈骗识别智能体｜数据治理总纲"
    set_font(header.runs[0], 9, color=MUTED)
    add_page_number(sec.footer.paragraphs[0])


def add_title(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("金融诈骗转账前场景数据整理总纲")
    set_font(r, 24, bold=True, color=DARK_BLUE)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run("项目数据整理、提示词设计与阶段验收的统一依据｜V1.0")
    set_font(r, 11, color=MUTED)

    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    cell = table.cell(0, 0)
    set_cell_width(cell, 9360)
    shade(cell, LIGHT_BLUE)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("核心约束：标签与训练文本分别从官方原文独立产生；训练文本只呈现待判断交易发生前用户能够知道的事实。")
    set_font(r, 10.5, bold=True, color=DARK_BLUE)


def add_inline(paragraph, text):
    parts = re.split(r"(`[^`]+`|\*\*[^*]+\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_font(run, 10.5, bold=True)
        elif part.startswith("`"):
            run = paragraph.add_run(part[1:-1])
            set_font(run, 9.5, color=DARK_BLUE, name="Consolas")
        else:
            run = paragraph.add_run(part)
            set_font(run, 10.5)


def add_bullet(doc, text, numbered=False):
    p = doc.add_paragraph(style="List Number" if numbered else "List Bullet")
    p.paragraph_format.left_indent = Inches(0.38)
    p.paragraph_format.first_line_indent = Inches(-0.18)
    p.paragraph_format.space_after = Pt(3)
    add_inline(p, text)


def add_code(doc, lines):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    cell = table.cell(0, 0)
    set_cell_width(cell, 9360)
    shade(cell, LIGHT_GRAY)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run("\n".join(lines))
    set_font(r, 8.7, color=RGBColor(45, 55, 65), name="Consolas")


def build():
    doc = Document()
    configure(doc)
    add_title(doc)
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    code_buffer = []
    in_code = False
    for raw in lines:
        line = raw.rstrip()
        if line.startswith("# "):
            continue
        if line == "---":
            continue
        if line.startswith("```"):
            if in_code:
                add_code(doc, code_buffer)
                code_buffer = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_buffer.append(line)
            continue
        if not line:
            continue
        if line.startswith("**版本：") or line.startswith("**性质：") or line.startswith("**适用范围："):
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            add_inline(p, line.replace("  ", ""))
            continue
        if line.startswith("## "):
            doc.add_paragraph(line[3:], style="Heading 1")
            continue
        if line.startswith("### "):
            doc.add_paragraph(line[4:], style="Heading 2")
            continue
        if re.match(r"^\d+\. ", line):
            add_bullet(doc, re.sub(r"^\d+\. ", "", line), numbered=True)
            continue
        if line.startswith("- "):
            add_bullet(doc, line[2:])
            continue
        if line.startswith("> "):
            table = doc.add_table(rows=1, cols=1)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.autofit = False
            cell = table.cell(0, 0)
            set_cell_width(cell, 9360)
            shade(cell, "F4F6F9")
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            add_inline(p, line[2:])
            continue
        p = doc.add_paragraph()
        add_inline(p, line)

    doc.core_properties.title = "金融诈骗转账前场景数据整理总纲"
    doc.core_properties.subject = "诈骗案例原始数据、最小标签、用户视角训练文本与质量控制"
    doc.core_properties.author = "金融诈骗识别智能体项目组"
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()
