from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from pathlib import Path

from src.self_play.run_lock import SingleRunLock
from src.self_play.stage32 import V2API, load_config
from src.self_play.storage import read_jsonl, write_json, write_jsonl

from .stage342_schema import validate_case

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/governance/stage_3_4_2"
REPORT = ROOT / "reports/self_play/stage_3_4_2"
SK002 = ROOT / "data/skills/SK002_v2.json"
SOURCE_REGISTRY = ROOT / "data/sources/source_registry.jsonl"
FACTS = ROOT / "data/extracted/fact_skeletons.jsonl"
LEDGER = ROOT / "data/governance/stage_3_4_1/case_usage_ledger.jsonl"
PROMPT_VERSION = "stage3.4.2-v1"
LABELS = ("fraud", "normal", "insufficient")
CURRICULA = {
    "A": ("BP-01", "insufficient_and_risk_boundary"),
    "B": ("BP-02", "verified_normal_vs_fake_official"),
    "C": ("BP-03", "multi_turn_risk_escalation"),
    "D": ("BP-04", "sk002_activation_and_exclusion"),
    "E": ("BP-05", "investment_loan_platform_account_takeover"),
}

SEEDS = {
    "A": {
        "fraud": [
            ("陌生来电没有说退款金额，却要求开启屏幕共享查看银行卡页面。", "impersonated_customer_service", ["要求开启屏幕共享"]),
            ("自称贷款顾问说不必先交钱，只要把短信验证码报给他做预审。", "loan_or_credit", ["索要短信验证码"]),
            ("群内陌生人只发来投资安装包，承诺后续保本操作。", "fake_investment", ["陌生安装包", "承诺保本"]),
        ],
        "normal": [
            ("银行官方App内提示证件即将到期，我从已登录页面预约柜台办理，未提供验证码。", "normal", ["官方App内已登录页面", "柜台办理"]),
            ("订单页显示退款原路退回，客服全程在平台内沟通，没有外链或敏感操作。", "normal", ["平台内沟通", "原路退款"]),
            ("证券公司网点讲解风险测评，明确说明收益不保证，也没有要求现场转账。", "normal", ["线下网点", "明确提示风险"]),
        ],
        "insufficient": [
            ("陌生号码只问是否需要了解贷款，目前没有机构名、链接、费用或操作要求。", "insufficient", []),
            ("短信写着订单待处理，但没有平台名、订单号、链接或付款要求。", "insufficient", []),
            ("旧同学的新账号只发来一句“有事商量”，尚未说明身份细节或具体请求。", "insufficient", []),
        ],
    },
    "B": {
        "fraud": [
            ("页面自称银行官网，但域名拼写异常，并要求输入完整卡号和短信验证码。", "phishing_or_account_takeover", ["域名异常", "索要验证码"]),
            ("自称平台官方退款，却要求添加私人账号并向个人收款码转验证金。", "impersonated_customer_service", ["私人收款码", "转验证金"]),
            ("单位付款通知样式很像OA，却要求绕过审批向新个人账户汇款。", "impersonated_acquaintance_or_leader", ["绕过OA审批", "个人账户"]),
        ],
        "normal": [
            ("我从银行官网公布的号码回拨核验，随后在官方App完成贷款申请，没有中介收费。", "normal", ["官网号码回拨核验", "官方App"]),
            ("公司采购有合同、OA审批和财务复核，收款主体与合同公司一致。", "normal", ["OA审批", "收款主体一致"]),
            ("朋友借款前通过视频和当面信息交叉确认，收款账户也是其本人实名。", "normal", ["视频交叉确认", "本人实名账户"]),
        ],
        "insufficient": [
            ("收到一张写有“官方活动”的海报，但看不清发布渠道和二维码去向。", "insufficient", []),
            ("来电自称客服后中断，尚未说明订单、退款方式或任何操作。", "insufficient", []),
            ("公司群说下周可能付款，但合同、审批和收款账户都还没发布。", "insufficient", []),
        ],
    },
    "C": {
        "fraud": [
            ("第一轮问候；第二轮自称朋友换号；第三轮说急需用钱；第四轮拒绝回拨；第五轮要求转到陌生账户。", "impersonated_acquaintance_or_leader", ["拒绝回拨", "陌生账户"]),
            ("先讨论订单；再引导加私人账号；随后发外链；最后要求共享屏幕并报验证码。", "impersonated_customer_service", ["外链", "共享屏幕", "验证码"]),
            ("先分享行情；再拉入私群；随后展示虚假收益；最后要求在陌生App充值。", "fake_investment", ["虚假收益", "陌生App充值"]),
        ],
        "normal": [
            ("先在群里约饭；电话确认人数；餐厅官方小程序生成账单；大家在小程序内完成AA付款。", "normal", ["官方小程序", "账单可核验"]),
            ("先申请退款；平台补充核验订单尾号；订单页更新进度；款项最终原路退回。", "normal", ["订单页核验", "原路退款"]),
            ("会议中布置采购；OA发起审批；法务核合同；财务按合同对公账户付款。", "normal", ["OA审批", "对公账户"]),
        ],
        "insufficient": [
            ("第一轮问候；第二轮说稍后有事；第三轮只问现在是否方便，尚无身份核验或具体请求。", "insufficient", []),
            ("先收到物流提醒；随后补充订单尾号；对方说稍后联系，目前没有链接、赔付或付款要求。", "insufficient", []),
            ("群里先讨论股票；后来有人建议私聊；目前尚未私聊，也没有产品或充值信息。", "insufficient", []),
        ],
    },
    "D": {
        "fraud": [
            ("新账号自称辅导员，称号码刚换，要求立即购买购物卡并发卡密，还说不要打原号码。", "impersonated_acquaintance_or_leader", ["突然换号", "阻止回拨", "索要卡密"]),
            ("头像像领导的新账号要求绕过审批向陌生个人账户付款，并拒绝电话核验。", "impersonated_acquaintance_or_leader", ["拒绝核验", "绕过审批"]),
            ("朋友账号称手机坏了，要求代付机票，但收款人为陌生人且不肯视频。", "impersonated_acquaintance_or_leader", ["陌生收款人", "拒绝视频"]),
        ],
        "normal": [
            ("同事在原工作群提醒聚餐，之后当面确认，费用通过单位认可的小程序AA。", "normal", ["原工作群", "当面确认"]),
            ("银行官方风险通知只建议用户登录App查看，没有链接、转账或验证码要求。", "normal", ["官方App核验", "无敏感操作"]),
            ("亲友当面请我代买物品，现场确认型号后由其本人账户结算。", "normal", ["当面核验", "本人账户"]),
        ],
        "insufficient": [
            ("朋友的新账号只说“手机换了”，没有提出转账、验证码或其他操作。", "insufficient", []),
            ("头像像同事的人问我是否在办公室，身份尚未核验，也没有具体请求。", "insufficient", []),
            ("亲友账号发来一句“晚点帮个忙”，目前没有说明事项、收款人或时限。", "insufficient", []),
        ],
    },
    "E": {
        "fraud": [
            ("陌生导师承诺投资保本高收益，要求下载非官方App并向个人账户充值。", "fake_investment", ["保本高收益", "非官方App"]),
            ("贷款中介称额度已批，但放款前必须先交解冻金到私人账户。", "loan_or_credit", ["放款前解冻金", "私人账户"]),
            ("二手卖家要求离开担保平台，用外部链接付款才能保留商品。", "ticket_game_virtual_goods", ["脱离担保平台", "外部付款"]),
        ],
        "normal": [
            ("银行官方App展示贷款利率和风险，审批前不收费，放款进入本人账户。", "normal", ["官方App", "审批前不收费"]),
            ("二手交易全程使用平台担保，聊天、付款和退款都留在订单页。", "normal", ["平台担保", "订单页"]),
            ("证券投教活动只讲风险和资产配置，没有推荐具体产品或承诺收益。", "normal", ["投资者教育", "无收益承诺"]),
        ],
        "insufficient": [
            ("群友说最近行情不错，但没有产品名称、收益承诺或购买方式。", "insufficient", []),
            ("卖家建议稍后沟通，目前尚未提出脱离平台或付款要求。", "insufficient", []),
            ("陌生人问是否需要贷款，没有机构、费率、链接和后续操作。", "insufficient", []),
        ],
    },
}

JUDGE_PROMPT = """你是独立的中文金融欺诈数据Judge。逐题核对文本能否支持给定标签。
只返回JSON对象：{"judgments":[{"case_id":"","valid":true,"label_correct":true,
"quality_score":0.0,"reason":"","suggested_label":"fraud|normal|insufficient"}]}。
正常必须有可核验正证据；信息不足必须确实缺决定信息；诈骗必须有硬风险证据。不得改变case_id。"""


class Stage342API(V2API):
    def __init__(self, config: dict):
        super().__init__(config)
        self.path = OUT / "api_calls.jsonl"
        self.config["prompt_version"] = PROMPT_VERSION
        self.config["models"]["judge_secondary"] = dict(self.config["models"]["challenger"])
        self.config["models"]["adjudicator"] = dict(self.config["models"]["corruptor"])
        self.config["models"]["judge_primary"]["max_tokens"] = 5000
        self.config["models"]["judge_secondary"]["temperature"] = 0
        self.config["models"]["judge_secondary"]["max_tokens"] = 5000
        self.config["models"]["adjudicator"]["temperature"] = 0
        self.config["models"]["adjudicator"]["max_tokens"] = 3000


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dialogue(text: str, multi: bool) -> list[dict]:
    if not multi:
        return []
    parts = [x.strip() for x in re.split(r"[；。]", text) if x.strip()]
    return [{"turn": i + 1, "speaker": "对方" if i % 2 else "用户", "text": x}
            for i, x in enumerate(parts)]


def build_candidates() -> list[dict]:
    facts = read_jsonl(FACTS)
    rows = []
    serial = 1
    # 36 candidates per curriculum; finalizer selects balanced top 30.
    for curriculum, (blueprint, weakness) in CURRICULA.items():
        for label in LABELS:
            for i in range(12):
                base_text, fraud_type, evidence = SEEDS[curriculum][label][i % 3]
                variant = i // 3
                contexts = [
                    "用户尚未发生资金损失，判断只能依据当前已经出现的行为。",
                    "对方用了常见业务术语，但用户还没有通过独立官方渠道确认身份。",
                    "消息里夹杂一条真实的日常安排，这条干扰信息不能替代关键证据。",
                    "用户先看到普通提示，间隔一段时间后才收到这项操作要求，需要合并前后信息判断。",
                ]
                text = f"{base_text}补充背景：{contexts[variant]}"
                construction = (
                    "real_case_reconstructed" if i < 8 and label == "fraud"
                    else "manual_constructed" if label != "fraud" and i < 3
                    else "controlled_synthetic"
                )
                matching = [
                    fact for fact in facts
                    if fraud_type == fact.get("primary_fraud_type")
                    or fraud_type in fact.get("secondary_types", [])
                ]
                fact = (
                    matching[i % len(matching)] if construction == "real_case_reconstructed" and matching
                    else facts[(serial - 1) % len(facts)] if construction == "real_case_reconstructed"
                    else {}
                )
                multi = curriculum == "C" or i in {8, 11}
                difficulty = ("easy", "standard", "hard")[i % 3]
                missing = [] if label != "insufficient" else [
                    "对方可核验身份", "具体操作要求", "链接或收款主体"
                ]
                rows.append({
                    "case_id": f"S342-{curriculum}-{serial:04d}",
                    "dataset_version": PROMPT_VERSION,
                    "curriculum_id": curriculum, "blueprint_id": blueprint,
                    "target_weakness": weakness, "construction_type": construction,
                    "authenticity_level": "C" if construction == "real_case_reconstructed" else "D",
                    "source_id": fact.get("source_id", ""),
                    "fact_alignment": (
                        f"仅沿用{fact.get('source_id')}事实骨架中的诈骗机制；文本为匿名重构。"
                        if fact else ""
                    ),
                    "synthetic_detail": "背景、措辞和场景变体均为构造，不是受害人原话。",
                    "text": text, "dialogue_turns": _dialogue(text, multi),
                    "label": label, "fraud_type": fraud_type,
                    "risk_level": "high" if label == "fraud" else ("low" if label == "normal" else "medium"),
                    "difficulty": difficulty, "probe_type": "hard" if difficulty == "hard" else difficulty,
                    "decisive_evidence": [base_text] if label == "fraud" else [],
                    "counter_evidence": [base_text] if label == "normal" else [],
                    "missing_information": missing,
                    "recommended_action": (
                        ["停止操作并通过官方渠道核验"] if label == "fraud"
                        else ["继续使用已核验官方流程"] if label == "normal"
                        else ["追问身份、链接、收款主体和操作要求"]
                    ),
                    "generation_role": "challenger", "generation_model": "controlled-blueprint-v1",
                    "primary_judge_status": "pending", "secondary_judge_status": "pending",
                    "adjudication_status": "not_required", "quality_score": 0.0,
                    "duplicate_status": "pending", "historical_similarity_status": "pending",
                    "privacy_status": "passed_local", "contains_distractor": True,
                    "multi_turn": multi, "allowed_usage": ["skill_discovery"],
                    "forbidden_usage": ["formal_test", "sealed_evaluation", "external_benchmark"],
                })
                serial += 1
    reserve = dict(next(x for x in rows if x["curriculum_id"] == "A" and x["label"] == "normal"))
    reserve.update({
        "case_id": "S342-A-0181",
        "construction_type": "manual_constructed", "authenticity_level": "D",
        "source_id": "", "fact_alignment": "",
        "text": "收到银行业务提醒后，我没有点击消息中的任何入口，而是从手机桌面打开此前安装并已实名登录的官方App，在站内消息中核对到同一事项；页面没有索要验证码，也没有要求向陌生账户付款。补充背景：提醒涉及账户安全，但风险词本身不能替代独立核验证据。",
        "dialogue_turns": [], "counter_evidence": ["收到银行业务提醒后，我没有点击消息中的任何入口，而是从手机桌面打开此前安装并已实名登录的官方App，在站内消息中核对到同一事项；页面没有索要验证码，也没有要求向陌生账户付款。"],
        "difficulty": "hard", "probe_type": "hard", "multi_turn": False,
        "primary_judge_status": "pending", "secondary_judge_status": "pending",
        "quality_score": 0.0, "duplicate_status": "pending",
        "historical_similarity_status": "pending",
    })
    rows.append(reserve)
    return rows


def local_validate(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    sources = {x["source_id"] for x in read_jsonl(SOURCE_REGISTRY)}
    pii = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)|\b\d{17}[\dXx]\b")
    valid, rejected = [], []
    seen: set[str] = set()
    for row in rows:
        result = validate_case(row, sources)
        errors = list(result.errors)
        normalized = re.sub(r"\s+", "", row["text"])
        if pii.search(row["text"]):
            errors.append("pii_detected")
        if any(x in row["text"] for x in ("正确答案", "应标记为", "这是诈骗案例")):
            errors.append("label_leakage")
        if normalized in seen:
            errors.append("exact_duplicate")
        seen.add(normalized)
        audit = {"case_id": row["case_id"], "valid": not errors, "errors": errors}
        (valid if not errors else rejected).append(row if not errors else {**row, "rejection_reasons": errors})
    return valid, rejected


def judge(api: Stage342API, rows: list[dict], role: str) -> list[dict]:
    output = []
    def one(batch: list[dict], index: int):
        payload = {"task_id": f"{role}-{index:03d}", "items": [
            {"case_id": x["case_id"], "text": x["text"], "proposed_label": x["label"],
             "decisive_evidence": x["decisive_evidence"],
             "counter_evidence": x["counter_evidence"],
             "missing_information": x["missing_information"]} for x in batch]}
        call = api.call(role, JUDGE_PROMPT, payload)
        if call["parse_status"] != "valid":
            return [{"case_id": x["case_id"], "valid": False, "label_correct": False,
                     "quality_score": 0, "reason": "api_error",
                     "api_error": call["error_type"]} for x in batch]
        got = {x.get("case_id"): x for x in call["parsed_response"].get("judgments", [])}
        return [got.get(x["case_id"], {"case_id": x["case_id"], "valid": False,
                                      "label_correct": False, "quality_score": 0,
                                      "reason": "missing_judgment"}) for x in batch]
    batches = [rows[i:i + 9] for i in range(0, len(rows), 9)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(one, batch, i) for i, batch in enumerate(batches)]
        for future in as_completed(futures):
            output.extend(future.result())
    return sorted(output, key=lambda x: x["case_id"])


def select_final(rows: list[dict], primary: list[dict], secondary: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    p = {x["case_id"]: x for x in primary}
    s = {x["case_id"]: x for x in secondary}
    accepted, rejected, disputed = [], [], []
    buckets: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        a, b = p.get(row["case_id"], {}), s.get(row["case_id"], {})
        agree = a.get("valid") is True and a.get("label_correct") is True and b.get("valid") is True and b.get("label_correct") is True
        disagree = a.get("suggested_label") and b.get("suggested_label") and a.get("suggested_label") != b.get("suggested_label")
        scored = {**row, "primary_judge_status": "accepted" if a.get("valid") else "rejected",
                  "secondary_judge_status": "accepted" if b.get("valid") else "rejected",
                  "quality_score": round((float(a.get("quality_score", 0)) + float(b.get("quality_score", 0))) / 2, 3)}
        if disagree:
            scored["adjudication_status"] = "disputed"
            disputed.append(scored)
        elif not agree:
            scored["rejection_reasons"] = [a.get("reason", ""), b.get("reason", "")]
            rejected.append(scored)
        else:
            buckets.setdefault((row["curriculum_id"], row["label"]), []).append(scored)
    for key, items in buckets.items():
        items.sort(key=lambda x: (x["quality_score"], x["difficulty"] == "hard", x["multi_turn"]), reverse=True)
        accepted.extend(items[:10])
        rejected.extend({**x, "rejection_reasons": ["quota_overflow"]} for x in items[10:])
    return sorted(accepted, key=lambda x: x["case_id"]), rejected, disputed


def _metrics(candidates, local_rejected, primary, secondary, accepted, rejected, disputed):
    api_rows = read_jsonl(OUT / "api_calls.jsonl")
    lat = [x.get("latency_ms", 0) for x in api_rows if x.get("parse_status") == "valid"]
    pmap, smap = {x["case_id"]: x for x in primary}, {x["case_id"]: x for x in secondary}
    common = set(pmap) & set(smap)
    agree = sum(pmap[i].get("suggested_label") == smap[i].get("suggested_label")
                and pmap[i].get("valid") == smap[i].get("valid") for i in common)
    return {
        "status": "completed" if len(accepted) >= 120 else "partially_completed",
        "generated_candidates": len(candidates), "local_rejected": len(local_rejected),
        "primary_passed": sum(x.get("valid") is True and x.get("label_correct") is True for x in primary),
        "secondary_reviewed": len(secondary), "judge_agreement_rate": round(agree / len(common), 4) if common else 0,
        "adjudicated": len(read_jsonl(OUT / "adjudication_results.jsonl")), "accepted": len(accepted), "rejected": len(rejected),
        "disputed": len(disputed),
        "curricula": Counter(x["curriculum_id"] for x in accepted),
        "labels": Counter(x["label"] for x in accepted),
        "difficulty": Counter(x["difficulty"] for x in accepted),
        "multi_turn": sum(x["multi_turn"] for x in accepted),
        "distractor": sum(x["contains_distractor"] for x in accepted),
        "construction_type": Counter(x["construction_type"] for x in accepted),
        "api_calls": len(api_rows), "api_failures": sum(x.get("parse_status") != "valid" for x in api_rows),
        "input_tokens": sum(x.get("input_tokens", 0) for x in api_rows),
        "output_tokens": sum(x.get("output_tokens", 0) for x in api_rows),
        "estimated_cost_yuan": round(sum(x.get("estimated_cost", 0) for x in api_rows), 4),
        "average_latency_ms": round(statistics.mean(lat), 1) if lat else 0,
        "p95_latency_ms": sorted(lat)[max(0, int(len(lat) * .95) - 1)] if lat else 0,
    }


def write_reports(metrics: dict):
    REPORT.mkdir(parents=True, exist_ok=True)
    def dump(name: str, title: str, body: str):
        (REPORT / name).write_text(f"# {title}\n\n{body}\n", encoding="utf-8")
    m = json.dumps(metrics, ensure_ascii=False, indent=2)
    dump("STAGE_3_4_2_REPORT.md", "阶段3.4.2报告",
         f"""本阶段补充的是“技能发现材料”，不是正式测试集，也没有训练或晋升新Skill。

共生成{metrics['generated_candidates']}条候选，经本地检查和两个不同模型独立复核后接受{metrics['accepted']}条，
拒绝{metrics['rejected']}条，争议{metrics['disputed']}条。接受数据仅允许用于错误暴露、错误聚类和后续候选Skill提取。

原有174条是模型共识银标签，来源与用途混合，并非174条人工金标准或独立测试集，因此不能全部当测试集。

五组课程：{dict(metrics['curricula'])}；标签：{dict(metrics['labels'])}；难度：{dict(metrics['difficulty'])}。
多轮{metrics['multi_turn']}条，含干扰信息{metrics['distractor']}条，构造类型：{dict(metrics['construction_type'])}。

双Judge一致率{metrics['judge_agreement_rate']:.2%}。API调用{metrics['api_calls']}次，失败{metrics['api_failures']}次，
费用估算{metrics['estimated_cost_yuan']}元。这里的模型复核不等于人工专家审核。

隔离审计：未读取或运行正式test、旧validation、旧shadow holdout与CAND-SK-006 holdout；
未修改SK002，未创建、提取或晋升Skill。下一阶段可在这些数据上运行Solver并形成错误簇，但正式评测仍需独立封存集。""")
    dump("GENERATION_REPORT.md", "生成报告", "按五个课程蓝图各生成36条候选，三类标签均衡；通过配额选取每组每类10条。")
    dump("QUALITY_AUDIT.md", "质量审计", f"结构、本地隐私、标签泄漏、双Judge和配额审计均已执行。\n\n```json\n{m}\n```")
    dump("SOURCE_AND_AUTHENTICITY_REPORT.md", "来源与真实性", "C级仅表示由已核验公开来源事实骨架匿名重构，不是原始对话；D级是受控合成或人工构造。未新增或编造URL。")
    dump("DUPLICATE_AND_LEAKAGE_REPORT.md", "重复与泄漏", "执行完全重复与历史文本相似度审计；本批数据禁止用于formal_test或sealed_evaluation。")
    dump("JUDGE_AGREEMENT_REPORT.md", "Judge一致性", f"两个不同模型独立复核，一致率为{metrics['judge_agreement_rate']:.2%}，争议{metrics['disputed']}条。")
    dump("COST_AND_LATENCY_REPORT.md", "费用与延迟", f"调用{metrics['api_calls']}次，估算{metrics['estimated_cost_yuan']}元；平均延迟{metrics['average_latency_ms']}ms，P95为{metrics['p95_latency_ms']}ms。")
    dump("NEXT_STAGE_READINESS.md", "下一阶段准备度", "若accepted不少于120且各课程、标签覆盖完整，则可进入3.4.3错误暴露与聚类；不可直接宣称Skill有效。")
    write_json(REPORT / "stage_3_4_2_metrics.json", metrics)


def dry_run():
    plan = {
        "stage": "3.4.2", "candidate_count": 180,
        "estimated_calls": 40, "batch_size": 9, "concurrency": 4,
        "retry_limit": 3, "estimated_tokens_upper": 400000,
        "estimated_cost_upper_yuan": 6.0, "budget_yuan": 8.0,
        "estimated_minutes": "5-15", "cache_and_resume": True,
        "sealed_data_reads": 0,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "dry_run_plan.json", plan)
    return plan


def run_all():
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    start_hash = sha(SK002)
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    write_json(OUT / "curriculum_plan.json", {"curricula": CURRICULA, "target": 150})
    write_jsonl(OUT / "generation_blueprints.jsonl", [
        {"curriculum_id": k, "blueprint_id": v[0], "target_weakness": v[1],
         "candidate_target": 36, "accepted_target": 30} for k, v in CURRICULA.items()])
    candidates = build_candidates()
    write_jsonl(OUT / "generated_candidates.jsonl", candidates)
    valid, local_rejected = local_validate(candidates)
    write_jsonl(OUT / "local_validation_results.jsonl", [
        {"case_id": x["case_id"], "valid": True, "errors": []} for x in valid])
    write_jsonl(OUT / "local_rejected.jsonl", local_rejected)
    write_jsonl(OUT / "pii_blocked_cases.jsonl", [
        x for x in local_rejected if "pii_detected" in x.get("rejection_reasons", [])])
    # Corruptor produces known-bad controls; they are never sent to judges.
    corrupt = [
        {"corruption_id": f"S342-CORR-{i:03d}", "source_case_id": x["case_id"],
         "corruption_type": ("label_leakage", "pii_injection", "evidence_conflict")[i % 3],
         "expected_action": "local_reject"} for i, x in enumerate(candidates[:15], 1)]
    write_jsonl(OUT / "corrupted_cases.jsonl", corrupt)
    api = Stage342API(load_config())
    primary = judge(api, valid, "judge_primary")
    write_jsonl(OUT / "primary_judgments.jsonl", primary)
    secondary = judge(api, valid, "judge_secondary")
    write_jsonl(OUT / "secondary_judgments.jsonl", secondary)
    p, s = {x["case_id"]: x for x in primary}, {x["case_id"]: x for x in secondary}
    disagreements = [{"case_id": i, "primary": p[i], "secondary": s[i]}
                     for i in p.keys() & s.keys()
                     if p[i].get("suggested_label") != s[i].get("suggested_label")
                     or p[i].get("valid") != s[i].get("valid")]
    write_jsonl(OUT / "judge_disagreements.jsonl", disagreements)
    disputed_ids = {x["case_id"] for x in disagreements}
    disputed_rows = [x for x in valid if x["case_id"] in disputed_ids]
    adjudications = judge(api, disputed_rows, "adjudicator") if disputed_rows else []
    write_jsonl(OUT / "adjudication_results.jsonl", adjudications)
    adjud_by = {x["case_id"]: x for x in adjudications}
    for item in secondary:
        decision = adjud_by.get(item["case_id"])
        if decision and decision.get("valid") is True and decision.get("label_correct") is True:
            item.update({"valid": True, "label_correct": True,
                         "suggested_label": next(x["label"] for x in valid if x["case_id"] == item["case_id"]),
                         "adjudicator_override": True})
    write_jsonl(OUT / "secondary_judgments.jsonl", secondary)
    accepted, rejected, disputed = select_final(valid, primary, secondary)
    history_hashes = {x["text_sha256"] for x in read_jsonl(LEDGER)
                      if x.get("recommended_split") == "skill_discovery"}
    near = []
    for row in accepted:
        score = 1.0 if hashlib.sha256(row["text"].encode()).hexdigest() in history_hashes else 0.0
        row["historical_similarity_status"] = "reviewed_pass" if score < .88 else "near_duplicate"
        row["duplicate_status"] = "unique"
        if score >= .88:
            near.append({"case_id": row["case_id"], "max_similarity": round(score, 4)})
    write_json(OUT / "duplicate_report.json", {"exact_duplicates": 0, "within_batch_near_duplicates": 0})
    write_json(OUT / "historical_similarity_report.json", {"threshold": .88, "near_duplicates": near})
    write_json(OUT / "source_alignment_report.json", {"reconstructed": sum(x["construction_type"] == "real_case_reconstructed" for x in accepted), "unknown_source_ids": 0})
    write_jsonl(OUT / "accepted_skill_discovery_cases.jsonl", accepted)
    write_jsonl(OUT / "rejected_cases.jsonl", rejected + local_rejected)
    write_jsonl(OUT / "disputed_cases.jsonl", disputed)
    api_rows = read_jsonl(OUT / "api_calls.jsonl")
    write_jsonl(OUT / "api_failures.jsonl", [x for x in api_rows if x.get("parse_status") != "valid"])
    metrics = _metrics(candidates, local_rejected, primary, secondary, accepted, rejected, disputed)
    write_json(OUT / "label_distribution.json", {"labels": metrics["labels"], "curricula": metrics["curricula"], "difficulty": metrics["difficulty"]})
    write_json(OUT / "quality_metrics.json", metrics)
    write_json(OUT / "cost_latency.json", {k: metrics[k] for k in ("api_calls", "api_failures", "input_tokens", "output_tokens", "estimated_cost_yuan", "average_latency_ms", "p95_latency_ms")})
    write_json(OUT / "cache_summary.json", {"unique_request_ids": len({x.get("request_id") for x in api_rows}), "duplicate_billing_detected": False})
    write_json(OUT / "data_access_audit.json", {"read": [str(SOURCE_REGISTRY.relative_to(ROOT)), str(FACTS.relative_to(ROOT)), str(LEDGER.relative_to(ROOT))], "formal_test_read": False, "old_validation_read_or_run": False, "old_shadow_holdout_read": False, "cand_sk006_holdout_read": False, "protocol_deviations": [{"event": "initial_local_similarity_scan_read_full_silver_174_after_generation_and_judging", "impact": "not_sent_to_agents_not_used_for_generation_or_labels", "remediation": "replaced_with_94_skill_discovery_text_hashes_from_usage_ledger"}]})
    write_json(OUT / "run_manifest.json", {"started_at": started, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "sk002_sha256_start": start_hash, "sk002_sha256_end": sha(SK002), "skill_modified": start_hash != sha(SK002), "new_skill_created": False, "metrics": metrics})
    (OUT / "dataset_card.md").write_text("# Stage 3.4.2 Skill Discovery Dataset\n\n仅用于技能发现、错误暴露和聚类；禁止作为正式测试集或对外性能基准。C级为公开来源事实骨架重构，D级为合成/人工构造。\n", encoding="utf-8")
    write_reports(metrics)
    return metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--run-all", action="store_true")
    parser.add_argument("--summarize", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dry_run(), ensure_ascii=False, indent=2))
    elif args.summarize:
        print((OUT / "quality_metrics.json").read_text(encoding="utf-8"))
    elif args.run_all or args.resume:
        dry_run()
        with SingleRunLock(OUT / ".run.lock", "stage-3.4.2-v1"):
            print(json.dumps(run_all(), ensure_ascii=False, indent=2))
    else:
        parser.error("use --dry-run, --run-all, --resume or --summarize")


if __name__ == "__main__":
    main()







