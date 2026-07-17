from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUT = Path("docs/青盾_自进化金融反诈智能体_详细设计思路.docx")
NAVY = "17365D"
BLUE = "2F75B5"
TEAL = "1F7A8C"
LIGHT_BLUE = "EAF3F8"
LIGHT_GRAY = "F2F4F7"
MID_GRAY = "687386"
WHITE = "FFFFFF"
BLACK = "202124"
RED = "C00000"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=100, start=120, bottom=100, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{name}"))
        if node is None:
            node = OxmlElement(f"w:{name}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_run_font(run, size=10.5, bold=False, color=BLACK, font="Microsoft YaHei"):
    run.font.name = font
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), font)
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def add_para(doc, text="", size=10.5, bold=False, color=BLACK, before=0, after=6,
             align=WD_ALIGN_PARAGRAPH.LEFT, keep=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.keep_with_next = keep
    r = p.add_run(text)
    set_run_font(r, size=size, bold=bold, color=color)
    return p


def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(text)
    set_run_font(r, size=10.2)
    return p


def add_number(doc, text):
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(text)
    set_run_font(r, size=10.2)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    return p


def add_callout(doc, label, text, fill=LIGHT_BLUE):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.columns[0].width = Inches(6.35)
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    set_cell_margins(cell, 150, 180, 150, 180)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(f"{label}  ")
    set_run_font(r, bold=True, color=NAVY)
    r = p.add_run(text)
    set_run_font(r)
    add_para(doc, "", after=2)


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.style = "Table Grid"
    if widths is None:
        widths = [6.35 / len(headers)] * len(headers)
    for i, (h, width) in enumerate(zip(headers, widths)):
        cell = table.rows[0].cells[i]
        cell.width = Inches(width)
        set_cell_shading(cell, NAVY)
        set_cell_margins(cell, 110, 110, 110, 110)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        set_run_font(r, size=9.2, bold=True, color=WHITE)
    set_repeat_table_header(table.rows[0])
    for ridx, row in enumerate(rows):
        cells = table.add_row().cells
        for i, (value, width) in enumerate(zip(row, widths)):
            cells[i].width = Inches(width)
            set_cell_margins(cells[i], 100, 110, 100, 110)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if ridx % 2 == 1:
                set_cell_shading(cells[i], LIGHT_GRAY)
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(str(value))
            set_run_font(r, size=8.8)
    add_para(doc, "", after=3)
    return table


def configure_document(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.78)
    section.bottom_margin = Inches(0.72)
    section.left_margin = Inches(0.92)
    section.right_margin = Inches(0.92)

    normal = doc.styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string(BLACK)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.25

    for level, size, color, before, after in [
        (1, 16, NAVY, 14, 7), (2, 12.5, BLUE, 10, 5), (3, 11, TEAL, 8, 4)
    ]:
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    for name in ("List Bullet", "List Bullet 2", "List Number"):
        style = doc.styles[name]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(10.2)

    header = section.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run("青盾项目｜自进化金融反诈智能体设计指南")
    set_run_font(r, size=8.5, color=MID_GRAY)
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("比赛原型与研究设计稿 · 2026年7月")
    set_run_font(r, size=8.3, color=MID_GRAY)


def build():
    doc = Document()
    configure_document(doc)

    # Cover
    add_para(doc, "项目设计与开发指南", size=11, bold=True, color=TEAL, after=20)
    add_para(doc, "青盾：自进化金融反诈智能体", size=26, bold=True, color=NAVY, after=10)
    add_para(doc, "从已有论文与代码整合 Demo，到真实数据与正式实验", size=14, color=BLUE, after=22)
    add_callout(doc, "核心目标", "先用公开资源和少量人工样例跑通“识别—解释—评测—技能更新—回放选择”闭环；再在合规前提下收集、标注真实数据，形成可复现的正式研究结果。")
    add_table(doc, ["项目定位", "当前周期", "个人工程边界"], [[
        "青年转账场景反诈干预 Agent",
        "1–2 周完成可运行小 Demo",
        "不训练大模型参数；使用 API + 规则 + 案例 + 自然语言技能"
    ]], [2.0, 1.5, 2.85])
    add_para(doc, "适用对象：第一次独立开发 AI 项目的本科生及三人比赛小组", size=9.5, color=MID_GRAY, after=4)
    add_para(doc, "文档版本：V1.0", size=9.5, color=MID_GRAY)
    doc.add_page_break()

    add_heading(doc, "0. 先看结论：你要做的到底是什么", 1)
    add_callout(doc, "一句话设计", "让反诈 Agent 在固定测试集上暴露错误，再由技能分析器把错误总结成可复用的判断技能；通过 hard/easy probe 回放选择最佳技能版本，使系统在不修改大模型参数的情况下逐轮改进。")
    add_para(doc, "这里的“自我进化”不是自己训练一个大模型，也不是让 Agent 无限制改写自身代码。第一阶段采用可审计的自然语言技能进化：每个新增技能都有来源案例、版本、测试成绩和人工确认状态。")
    add_heading(doc, "0.1 第一阶段交付物", 2)
    for x in [
        "一个命令即可运行的反诈检测 Demo；",
        "一套统一 JSON 输出，包括风险等级、诈骗类型、命中依据、追问和干预建议；",
        "一套红队 Challenger、Detector、Judge、Skill Analyzer、Replay 的最小闭环；",
        "至少 50–100 条公开/模拟案例，区分诈骗、正常和边界样本；",
        "进化前后指标对比，以及至少一组“修复弱点但没有学新忘旧”的案例。",
    ]:
        add_bullet(doc, x)
    add_heading(doc, "0.2 第一阶段明确不做", 2)
    add_bullet(doc, "不复现 Agent0 的 GRPO/ADPO，不运行 OPID 的参数蒸馏，不部署 7B/32B 模型集群。")
    add_bullet(doc, "不接工行真实交易系统，不使用真实银行卡、身份证、手机号和未经授权的聊天记录。")
    add_bullet(doc, "不把 110–1100 个 Agent 的 OASIS 社会仿真作为第一个 Demo。")

    add_heading(doc, "1. 参考论文和代码如何落到项目中", 1)
    add_table(doc, ["参考工作", "可用内容", "本项目用法", "不采用内容"], [
        ["Ctx2Skill", "Challenger/Reasoner/Judge；失败驱动技能；Cross-Time Replay", "作为自进化主框架；精简为 4 个角色", "32 并发、CL-Bench 数据格式"],
        ["Agent0", "能力边界任务；多次采样；多数投票；不确定性筛选", "对案例生成 3 个变体/判断，优先学习不稳定样本", "GRPO、ADPO、VeRL、SandboxFusion"],
        ["OPID", "episode-level 与 step-level hindsight skills", "从完整对话和关键追问步骤总结技能，保存到技能库", "on-policy 参数蒸馏、GPU 训练"],
        ["MultiAgent4Fraud", "欺诈/正常文本；轨迹检测；TP/FP/TN/FN；干预", "作为种子案例、评测方式和多轮轨迹设计参考", "OASIS 全量仿真、32B 模型服务"],
        ["RogueAgent", "共享反思、干预适应、群体行为", "作为后期多轮红队适应和扩展创新点", "第一版不引入代码依赖"],
    ], [1.15, 1.75, 2.2, 1.25])
    add_callout(doc, "工程原则", "引用论文思想，但重新实现精简模块；第三方仓库只保留在本地 references 研究区，不整体复制进主仓库。")

    add_heading(doc, "2. 系统整体架构", 1)
    add_para(doc, "用户侧主流程", bold=True, color=NAVY, keep=True)
    add_para(doc, "转账信息/聊天文本 → 基础规则 → 相似案例检索 → 相关技能检索 → Detector 综合判断 → 必要追问 → 风险报告 JSON → 用户干预/后台记录", color=TEAL)
    add_para(doc, "离线自进化流程", bold=True, color=NAVY, keep=True)
    add_para(doc, "种子案例 → Challenger 生成受控变体 → Detector 判断 → Judge 评分 → 失败/不稳定案例 → Skill Analyzer 总结技能 → 新技能版本 → hard/easy replay → 选择最佳版本", color=TEAL)
    add_heading(doc, "2.1 组件职责", 2)
    add_table(doc, ["组件", "输入", "输出", "第一版实现"], [
        ["Rule Engine", "文本、金额、收款场景", "命中规则与基础分", "Python 关键词/正则和明确规则"],
        ["Case Retriever", "用户文本", "Top-k 相似案例", "TF-IDF 或关键词；后续再用向量库"],
        ["Skill Retriever", "文本、疑似类型", "相关技能", "按诈骗类型和关键词筛选 JSON/Markdown"],
        ["Detector", "规则、案例、技能、对话", "结构化风险报告", "兼容 OpenAI 的模型 API；无 API 时规则基线"],
        ["Challenger", "已标注案例、已有困难点", "语义变体和边界案例", "受控 Prompt，只改写已有案例"],
        ["Judge", "标准标签、预测、rubrics", "通过/失败及原因", "程序检查为主，LLM 解释为辅"],
        ["Skill Analyzer", "失败轨迹", "episode/step skills", "合并 Ctx2Skill proposer+generator；采用 OPID 输出"],
        ["Replay Selector", "历史技能、hard/easy probes", "最佳技能版本", "固定回放并计算综合分"],
    ], [1.15, 1.35, 1.45, 2.4])

    add_heading(doc, "3. 输入和输出设计", 1)
    add_heading(doc, "3.1 用户输入", 2)
    for x in [
        "转账金额、收款对象关系、转账用途；",
        "用户粘贴的聊天文本；",
        "Detector 提出的 0–3 个追问及用户回答；",
        "可选上下文：是否通过官方平台、是否核验身份、是否被要求保密。",
    ]:
        add_bullet(doc, x)
    add_heading(doc, "3.2 统一输出 JSON", 2)
    add_callout(doc, "字段", "risk_level、risk_score、fraud_type、hit_signals、risk_reason、similar_case、follow_up_questions、intervention、manual_review、evidence_sources。")
    add_para(doc, "risk_score 在 Demo 阶段只能称为“综合风险指数”，不能宣传为真实欺诈概率。只有经过充分标注数据和概率校准后，才可以解释为概率。", color=RED)
    add_heading(doc, "3.3 风险分层", 2)
    add_table(doc, ["等级", "含义", "系统动作"], [
        ["低风险", "未发现明确风险，但不代表绝对安全", "提示常规核验，可继续操作"],
        ["中风险", "存在可疑信号或信息不足", "暂缓转账，提出关键追问"],
        ["高风险", "多个高危信号或明确诈骗模式", "暂停转账，保存证据，官方核实/96110，转人工"],
    ], [1.0, 2.5, 2.85])

    add_heading(doc, "4. 数据与材料设计", 1)
    add_heading(doc, "4.1 Demo 阶段需要的材料", 2)
    add_table(doc, ["材料", "建议数量", "来源", "用途"], [
        ["诈骗种子案例", "每类 5–10 条", "论文仓库、公开反诈宣传、权威公开案例", "知识库和红队改写起点"],
        ["正常转账案例", "30–50 条", "团队自行编写、不含隐私", "控制误报"],
        ["边界案例", "20–30 条", "人工设计", "检验追问和人工复核"],
        ["风险规则", "20–40 条", "权威宣传材料 + 人工复核", "确定性约束和解释"],
        ["干预模板", "每类 2–3 套", "96110/银行公开安全建议", "形成可执行建议"],
        ["固定测试集", "至少 50 条", "与知识库严格分开", "比较各技能版本"],
    ], [1.25, 1.0, 2.15, 1.95])
    add_heading(doc, "4.2 推荐案例字段", 2)
    add_para(doc, "case_id、text、label、fraud_type、risk_level、risk_signals、expected_questions、intervention、source、source_date、annotator、split、consent_status。")
    add_heading(doc, "4.3 数据必须分开", 2)
    add_table(doc, ["数据区", "Detector 是否可检索", "技能更新器是否可见", "用途"], [
        ["knowledge/train", "是", "是", "知识库与规则开发"],
        ["evolution", "可作为挑战输入", "是", "暴露错误、生成候选技能"],
        ["validation", "否", "否", "选择技能版本和阈值"],
        ["test", "否", "否", "最终一次性报告结果"],
    ], [1.45, 1.6, 1.6, 1.7])
    add_callout(doc, "防止数据泄漏", "固定测试集不得进入案例检索、Prompt 示例或技能更新输入。否则成绩提高可能只是“见过答案”，不能证明 Agent 真正进步。", fill="FFF2CC")

    add_heading(doc, "5. 自我进化机制详细设计", 1)
    add_heading(doc, "5.1 Challenger：受控生成困难案例", 2)
    add_para(doc, "Challenger 只基于已标注种子案例生成语义变体，不自由设计完整诈骗实施方案。每个变体继承标签，并记录 parent_case_id 和 transformation。")
    for x in [
        "同义改写：明显词换成隐晦表达；",
        "信息删除：移除一个显著关键词；",
        "情境替换：替换人物、平台、金额或时间；",
        "正常信息混入：加入可信细节形成边界案例；",
        "多轮拆分：把一次性诱导拆成 2–4 轮对话。",
    ]:
        add_bullet(doc, x)
    add_heading(doc, "5.2 Agent0 式能力边界采样", 2)
    add_number(doc, "同一案例生成 3 个表达版本，或让 Detector 用不同随机种子判断 3 次。")
    add_number(doc, "全对：当前较容易；全错：检查案例是否无效，再决定是否学习；结果不一致：能力边界案例。")
    add_number(doc, "优先把不稳定案例和有效漏判案例交给 Skill Analyzer，减少无意义 API 消耗。")
    add_heading(doc, "5.3 Judge：程序规则优先", 2)
    add_table(doc, ["检查项", "程序可自动检查", "LLM 辅助检查"], [
        ["JSON 格式", "字段、类型、枚举、缺失值", "不需要"],
        ["标签正确性", "fraud/normal、诈骗类型", "边界情况说明"],
        ["风险信号", "与标准信号集合计算召回", "判断同义表达是否等价"],
        ["干预建议", "是否包含暂停/核验/人工等关键项", "是否清晰、不过度恐吓"],
        ["事实依据", "引用案例/规则 ID 是否存在", "是否出现无依据编造"],
    ], [1.3, 2.4, 2.65])
    add_heading(doc, "5.4 OPID 式层次化技能", 2)
    add_para(doc, "每个失败轨迹输出一条 episode_skill 和最多 1–2 条 step_skills：")
    add_bullet(doc, "episode_skill：适用于整段研判流程的原则，例如“退款场景必须核查是否要求屏幕共享、验证码或远程控制”。")
    add_bullet(doc, "step_skill：仅适用于关键追问步骤，例如“当用户称对方是客服时，先要求其通过官方 App 主动联系，而不是继续使用对方提供的链接”。")
    add_heading(doc, "5.5 技能合并和人工门控", 2)
    add_para(doc, "技能状态分为 candidate、verified、rejected。系统自动生成 candidate；通过回放且经成员确认后改为 verified。候选技能不能覆盖人工硬规则。")
    add_heading(doc, "5.6 Hard / Easy Probe 与最佳版本", 2)
    add_bullet(doc, "Hard probe：当前漏判、类型错误、信号缺失或多次判断不一致的代表性案例，用来检查弱点是否修复。")
    add_bullet(doc, "Easy probe：当前稳定答对的诈骗和正常案例，用来检查是否“学新忘旧”或过度敏感。")
    add_para(doc, "每轮保存 skill-v0、skill-v1、skill-v2……所有版本分别回放两组 probe。简单综合分可用：Hard 正确率 × Easy 正确率；正式实验应同时报告误报率、召回率和 Macro-F1。")

    add_heading(doc, "6. Demo 技术方案", 1)
    add_heading(doc, "6.1 技术栈", 2)
    add_table(doc, ["层", "Demo 建议", "后续升级"], [
        ["语言", "Python 3.10+", "保持不变"],
        ["数据", "JSONL/CSV", "SQLite/PostgreSQL"],
        ["检索", "关键词或 TF-IDF", "Embedding + FAISS/Chroma"],
        ["模型", "一个兼容 OpenAI 的 API", "国产/开源模型对比或本地部署"],
        ["接口", "Python 函数，随后 FastAPI", "鉴权、日志、限流"],
        ["界面", "Streamlit 或组员现有前端", "完整 App"],
        ["测试", "unittest/pytest", "持续集成与回归测试"],
    ], [1.25, 2.2, 2.9])
    add_heading(doc, "6.2 仓库结构", 2)
    add_para(doc, "src/detector：规则、Detector 和 JSON schema；src/evolution：Challenger、Judge、Skill Analyzer、Replay；src/retrieval：案例/技能检索；data：示例与后续标注数据；tests：回归测试；docs：设计和协作说明。")
    add_heading(doc, "6.3 API 调用量控制", 2)
    add_bullet(doc, "第一轮每类只选 3–5 个种子案例，不做 32 并发。")
    add_bullet(doc, "每轮生成约 20 个变体，最多运行 2–3 轮。")
    add_bullet(doc, "程序能够判定的格式、标签和关键词问题不再调用 LLM Judge。")
    add_bullet(doc, "保存所有模型响应和哈希，调试时优先复用缓存。")

    add_heading(doc, "7. 两周阶段性任务", 1)
    add_table(doc, ["时间", "核心任务", "验收标准"], [
        ["第1天", "冻结诈骗分类、JSON schema、案例字段和数据划分", "文档和示例 JSON 可供前端直接使用"],
        ["第2天", "整理 30–50 条种子案例和 20 条正常案例", "来源可追溯、无隐私数据"],
        ["第3天", "完成规则基线与自动测试", "命令行可输出结构化结果，测试通过"],
        ["第4天", "完成简单案例检索与 Detector Prompt", "输出包含证据 ID，格式稳定"],
        ["第5天", "完成固定 validation/test 与指标脚本", "可报告 Recall、FPR、Macro-F1"],
        ["第6天", "完成 Challenger 受控改写", "每个变体有父案例和变换类型"],
        ["第7天", "完成 Judge 和失败日志", "能区分格式错、标签错、信号漏判"],
        ["第8天", "完成 Skill Analyzer", "能输出 episode/step skills 和来源案例"],
        ["第9天", "完成技能版本与 hard/easy replay", "自动选择最佳历史版本"],
        ["第10天", "跑 2–3 轮小实验", "保存每轮指标、技能、错误案例"],
        ["第11天", "与前端接口联调", "用户输入到风险结果页完整跑通"],
        ["第12天", "增加正常/边界样本并修复误报", "高召回同时不过度全判高风险"],
        ["第13天", "整理图表和典型案例", "形成进化前后对比和消融结果"],
        ["第14天", "冻结 Demo、录屏和备份", "新电脑按 README 能运行"],
    ], [0.9, 3.45, 2.0])

    add_heading(doc, "8. 正式数据阶段", 1)
    add_para(doc, "Demo 跑通后再进入真实数据工作，避免一开始陷入大量收集却没有稳定系统。正式数据可分三类：公开权威案例、经授权匿名问卷/情境判断、经授权并脱敏的对话或模拟交互。")
    add_heading(doc, "8.1 正式收集前必须完成", 2)
    for x in [
        "明确研究问题和标签定义；",
        "设计知情同意、退出机制和隐私说明；",
        "不收集姓名、身份证号、银行卡号、真实账号和可定位个人的信息；",
        "建立双人标注和分歧复核规则；",
        "先做 20–30 条试标注，计算一致性，再扩大规模；",
        "锁定 train/validation/test，避免后期反复移动样本。",
    ]:
        add_bullet(doc, x)
    add_heading(doc, "8.2 正式实验", 2)
    add_table(doc, ["实验", "回答的问题"], [
        ["基础 Prompt vs 规则", "明确规则是否降低明显漏判"],
        ["规则 vs 规则+RAG", "案例检索是否提高类型和依据质量"],
        ["无技能 vs 自进化技能", "技能更新是否真正提高固定测试表现"],
        ["无 replay vs replay", "历史回放是否减少过拟合和遗忘"],
        ["无 step skill vs 层次技能", "关键步骤技能是否改善多轮追问"],
        ["单次判断 vs 不确定性采样", "能力边界筛选是否提高单位 API 成本收益"],
    ], [2.2, 4.15])

    add_heading(doc, "9. 评价指标与结果展示", 1)
    add_table(doc, ["指标", "为什么重要"], [
        ["诈骗召回率", "漏掉多少真实诈骗；反诈任务不能只看准确率"],
        ["正常样本误报率", "是否把所有交易都判成高风险"],
        ["Macro-F1", "各诈骗类型是否相对均衡"],
        ["风险信号召回率", "有没有说出正确的风险依据"],
        ["干预完整率", "是否给出暂停、核实、保存证据和人工渠道"],
        ["JSON 合法率", "能否稳定接入前端"],
        ["进化增益", "最佳技能版本相对 v0 的提升"],
        ["API 成本/延迟", "系统是否具有工程可用性"],
    ], [2.1, 4.25])
    add_callout(doc, "答辩展示重点", "不要只展示最终分数。展示一个初始漏判案例、技能分析器生成的候选技能、回放选择结果，以及同类新案例在更新后被正确识别的完整链条。")

    add_heading(doc, "10. 风险、安全与合规", 1)
    for x in [
        "系统是教育和比赛原型，不替代银行、公安或专业人员判断；",
        "高风险结果必须允许人工复核，不能由大模型直接冻结账户或执行资金操作；",
        "红队只对已有案例做受控变体，禁止生成可直接执行的诈骗步骤；",
        "自动生成技能先进入 candidate，未经验证不得覆盖人工规则；",
        "记录模型、Prompt、技能版本和证据来源，保证结果可追溯；",
        "公开仓库不得提交 API Key、个人隐私、未经许可的数据和大模型权重。",
    ]:
        add_bullet(doc, x)

    add_heading(doc, "11. 三人协作建议", 1)
    add_table(doc, ["角色", "负责内容", "接口交付"], [
        ["Agent/知识负责人", "规则、案例检索、Detector、Challenger、Judge、技能与实验", "固定 JSON schema 和 /analyze 接口"],
        ["原型负责人", "用户输入、追问、结果页、后台看板", "消费 Mock/真实 JSON，不直接依赖模型内部"],
        ["数据/测试负责人", "案例整理、标注、固定测试集、误判记录、联调", "JSONL 数据、测试报告、问题清单"],
    ], [1.3, 3.2, 1.85])
    add_para(doc, "GitHub：main 只保留可运行版本；分别使用 agent-dev、frontend-dev、data-dev 分支；通过 Pull Request 合并。")

    add_heading(doc, "12. 验收清单", 1)
    for x in [
        "全新环境按照 README 能运行规则 Demo 和测试；",
        "输入至少三种场景能稳定输出统一 JSON；",
        "知识案例、进化案例、验证集、测试集物理分开；",
        "Challenger 生成的每个样本可追溯到父案例；",
        "Judge 同时记录程序评分和 LLM 评分；",
        "每个技能记录来源、版本、状态和测试成绩；",
        "至少保存一个 hard probe、一个诈骗 easy probe、一个正常 easy probe；",
        "展示至少两个技能历史版本的回放对比；",
        "仓库不包含密钥、隐私数据和第三方大型源码；",
        "结论明确区分模拟结果与真实世界有效性。",
    ]:
        add_bullet(doc, "□ " + x)

    add_heading(doc, "附录 A：建议的技能结构", 1)
    add_para(doc, "skill_id、name、fraud_type、description、episode_skill、step_skills、source_case_ids、status、version、created_at、validation_scores。")
    add_heading(doc, "附录 B：建议的失败日志", 1)
    add_para(doc, "run_id、round_id、case_id、skill_version、prediction、expected、failed_rubrics、judge_reason、uncertainty_score、candidate_skill_ids、model、prompt_version。")
    add_heading(doc, "附录 C：最小运行命令", 1)
    add_callout(doc, "当前仓库", "python -m src.demo\npython -m unittest discover -s tests -v")
    add_heading(doc, "附录 D：资源清单", 1)
    add_bullet(doc, "本地参考仓库：Ctx2Skill、Agent0、OPID、MultiAgent4Fraud、RogueAgent。")
    add_bullet(doc, "项目 GitHub：https://github.com/ZiHuang1013/financial-fraud-agent")
    add_bullet(doc, "后续需要：一个兼容 OpenAI 的模型接口、公开权威反诈材料、人工标注表、固定测试集、API 成本记录。")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(OUT.resolve())


if __name__ == "__main__":
    build()
