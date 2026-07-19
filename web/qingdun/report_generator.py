from __future__ import annotations

import argparse
import html
import io
import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


RED = colors.HexColor("#B31327")
DEEP_RED = colors.HexColor("#8F1020")
GREEN = colors.HexColor("#197A4D")
AMBER = colors.HexColor("#B7791F")
INK = colors.HexColor("#202833")
MUTED = colors.HexColor("#68758A")
LINE = colors.HexColor("#D9E0EA")
SOFT = colors.HexColor("#F5F7FA")


def safe(value: object, fallback: str = "--") -> str:
    text = str(value).strip() if value is not None else ""
    return html.escape(text or fallback)


def risk_color(level: str):
    return {
        "低风险": GREEN,
        "中风险": AMBER,
        "高风险": RED,
        "极高风险": DEEP_RED,
    }.get(level, MUTED)


def build_pdf(data: dict) -> bytes:
    pdfmetrics.registerFont(TTFont("QingDunCN", "/System/Library/Fonts/STHeiti Medium.ttc", subfontIndex=0))
    pdfmetrics.registerFont(TTFont("QingDunCN-Light", "/System/Library/Fonts/STHeiti Light.ttc", subfontIndex=0))
    pdfmetrics.registerFontFamily(
        "QingDunCN",
        normal="QingDunCN-Light",
        bold="QingDunCN",
        italic="QingDunCN-Light",
        boldItalic="QingDunCN",
    )
    buffer = io.BytesIO()
    level = str(data.get("risk_level", "待核验"))
    accent = risk_color(level)
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=27 * mm,
        bottomMargin=18 * mm,
        title="青盾风险处置凭证",
        author="青盾反诈专家 Agent 竞赛原型",
    )

    base = getSampleStyleSheet()
    body = ParagraphStyle(
        "BodyCN",
        parent=base["BodyText"],
        fontName="QingDunCN-Light",
        fontSize=8.6,
        leading=13,
        textColor=INK,
        wordWrap="CJK",
        spaceAfter=0,
    )
    small = ParagraphStyle(
        "SmallCN",
        parent=body,
        fontSize=7.5,
        leading=10.5,
        textColor=MUTED,
    )
    section = ParagraphStyle(
        "SectionCN",
        parent=body,
        fontSize=10.5,
        leading=14,
        textColor=INK,
        spaceBefore=4,
        spaceAfter=5,
    )
    label = ParagraphStyle(
        "LabelCN",
        parent=small,
        fontSize=7.2,
        leading=9,
        textColor=MUTED,
    )

    def paragraph(text: object, style=body):
        return Paragraph(safe(text), style)

    def field(title: str, value: object):
        return Paragraph(
            f'<font color="#68758A" size="7">{safe(title)}</font><br/>'
            f'<font color="#202833" size="9">{safe(value)}</font>',
            body,
        )

    def heading(title: str):
        return Paragraph(safe(title), section)

    def header_footer(canvas, doc):
        width, height = A4
        canvas.saveState()
        canvas.setFillColor(accent)
        canvas.rect(0, height - 20 * mm, width, 20 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("QingDunCN", 15)
        canvas.drawString(18 * mm, height - 12.5 * mm, "青盾风险处置凭证")
        canvas.setFont("QingDunCN-Light", 7.5)
        canvas.drawRightString(width - 18 * mm, height - 11.8 * mm, "银行端风险事件留痕 · 竞赛模拟")
        canvas.setStrokeColor(LINE)
        canvas.line(18 * mm, 13 * mm, width - 18 * mm, 13 * mm)
        canvas.setFillColor(MUTED)
        canvas.setFont("QingDunCN-Light", 6.8)
        canvas.drawString(18 * mm, 8.5 * mm, "仅用于工行杯竞赛演示，不连接真实银行系统，不作为真实交易或法律凭证。")
        canvas.drawRightString(width - 18 * mm, 8.5 * mm, f"第 {doc.page} 页")
        canvas.restoreState()

    story = []
    summary = Table(
        [
            [field("事件编号", data.get("event_id")), field("生成时间", data.get("generated_at") or data.get("created_at"))],
            [field("风险等级", level), field("综合评分", f'{data.get("risk_score", "--")} / 100')],
            [field("风险场景", data.get("fraud_type")), field("当前处置结果", data.get("action"))],
        ],
        colWidths=[82 * mm, 76 * mm],
    )
    summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SOFT),
        ("BOX", (0, 0), (-1, -1), 0.6, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([summary, Spacer(1, 5 * mm)])

    story.append(heading("一、脱敏交易信息"))
    transaction = Table(
        [[
            field("转账用途", data.get("purpose")),
            field("转账金额", f'¥ {data.get("amount", "--")}'),
            field("收款方", data.get("recipient_masked")),
            field("客户特征", data.get("customer_profile", "普通客户")),
            field("关系与账户", f'{data.get("relationship", "未记录")} / {"新收款人" if data.get("new_recipient") else "已有收款人"}'),
        ]],
        colWidths=[31.6 * mm] * 5,
    )
    transaction.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([transaction, Spacer(1, 3.5 * mm)])

    story.append(heading("二、风险判定依据"))
    signals = data.get("hit_signals") or ["未记录风险信号"]
    story.append(Paragraph(f'<font color="#68758A">命中信号：</font>{safe(" · ".join(map(str, signals)))}', body))
    story.append(Spacer(1, 1.5 * mm))
    story.append(Paragraph(f'<font color="#68758A">判断说明：</font>{safe(data.get("risk_reason"))}', body))
    story.append(Spacer(1, 2.5 * mm))

    consistency_checks = data.get("consistency_checks") or []
    consistency_findings = [item.get("detail") for item in consistency_checks if item.get("status") == "danger"]
    consistency_text = "；".join(filter(None, consistency_findings[:2])) or "未记录关键矛盾"
    story.append(Paragraph(
        f'<font color="#68758A">一致性核验：</font>{safe(data.get("consistency_status", "未记录"))} · {safe(consistency_text)}',
        small,
    ))
    story.append(Spacer(1, 2 * mm))

    breakdown = data.get("score_breakdown") or {}
    score_names = [("规则与场景", "context"), ("文本语义", "semantic"), ("核验问答", "verification"), ("交易特征", "transaction")]
    score_table = Table(
        [[field(name, f'{breakdown.get(key, 0)} 分') for name, key in score_names]],
        colWidths=[39.5 * mm] * 4,
    )
    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.extend([score_table, Spacer(1, 1.2 * mm), paragraph(data.get("risk_floor_reason"), small), Spacer(1, 3 * mm)])

    story.append(heading("三、处置建议与执行记录"))
    interventions = data.get("intervention") or ["暂无处置建议"]
    suggestion_rows = [[paragraph(str(index), label), paragraph(item)] for index, item in enumerate(interventions, 1)]
    suggestion_table = Table(suggestion_rows, colWidths=[8 * mm, 150 * mm])
    suggestion_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), accent),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.extend([suggestion_table, Spacer(1, 3 * mm)])

    timeline = data.get("timeline") or [{"time": data.get("created_at", "--"), "event": "完成风险评估"}]
    timeline_rows = [[paragraph("时间", label), paragraph("处置时间线", label)]]
    timeline_rows.extend([[paragraph(item.get("time"), small), paragraph(item.get("event"), small)] for item in timeline[-4:]])
    timeline_table = Table(timeline_rows, colWidths=[43 * mm, 115 * mm])
    timeline_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF2F6")),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.extend([timeline_table, Spacer(1, 3 * mm)])

    trace = Table(
        [[
            field("数据来源", data.get("data_source")),
            field("识别引擎", data.get("model_version")),
            field("记录状态", "已留存"),
        ]],
        colWidths=[52.6 * mm] * 3,
    )
    trace.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(trace)

    document.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    return buffer.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description="生成青盾风险处置凭证 PDF")
    parser.add_argument("--input", type=Path, help="JSON 输入文件；不提供时从 stdin 读取")
    parser.add_argument("--output", type=Path, help="PDF 输出文件；不提供时写入 stdout")
    args = parser.parse_args()
    raw = args.input.read_text(encoding="utf-8") if args.input else sys.stdin.read()
    payload = json.loads(raw)
    pdf_bytes = build_pdf(payload)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(pdf_bytes)
    else:
        sys.stdout.buffer.write(pdf_bytes)


if __name__ == "__main__":
    main()
