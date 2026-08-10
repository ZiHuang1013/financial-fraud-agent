"""Build the Stage 3.8.1 competition candidate Skill library without API calls."""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "data/splits/dev.jsonl"
S37 = ROOT / "data/self_play/v8/stage_3_7/accepted_development_cases.jsonl"
S37_ROLES = ROOT / "data/self_play/v8/stage_3_7/per_skill_development_sets.json"
OLD007 = ROOT / "data/self_play/v7/stage_3_6_2/compact_candidate_skill_007.json"
SK002 = ROOT / "data/skills/SK002_v2.json"
OUT = ROOT / "data/skills/library_v1"
REPORT = ROOT / "reports/skill_library/stage_3_8"

SKILLS = {
    "LIB-SK-001": ("三分类证据边界", "general"),
    "LIB-SK-002": ("身份冒充与可信渠道核验", "scenario"),
    "LIB-SK-003": ("资金诱导与利益承诺识别", "scenario"),
    "LIB-SK-004": ("敏感操作与账户接管识别", "behavior"),
    "LIB-SK-005": ("多轮风险累积与角色归因", "behavior"),
    "LIB-SK-006": ("交易前多源风险信号融合", "signal_fusion"),
}

REQUIRED = [
    "skill_id", "version", "status", "display_name", "category", "purpose",
    "project_role", "lineage", "evidence_summary", "applicable_when",
    "not_applicable_when", "required_input_signals", "optional_input_signals",
    "decision_steps", "positive_risk_signals", "counter_signals",
    "normal_case_protection", "insufficient_boundary", "fraud_recall_protection",
    "multi_turn_guidance", "follow_up_questions", "risk_level_guidance",
    "recommended_business_actions", "prohibited_actions", "conflicts_with",
    "conflict_resolution", "router_metadata", "support_case_ids",
    "construction_case_ids", "development_case_ids", "conflict_case_ids",
    "known_risks", "known_limitations", "forbidden_claims", "approval_status",
    "formal_test_validated", "production_ready", "version_history",
]


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def dump(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def dump_lines(path: Path, values: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in values), encoding="utf-8")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize() -> tuple[list[dict], dict]:
    role_map = json.loads(S37_ROLES.read_text(encoding="utf-8"))
    roles = {}
    for key, role in (("discovery_case_ids", "construction_support"),
                      ("development_case_ids", "development_validation"),
                      ("conflict_case_ids", "conflict_validation")):
        roles.update({x: role for x in role_map[key]})
    out = []
    for x in rows(DEV):
        out.append({**x, "label": x["binary_label"], "source_dataset": "dev_120",
                    "source_type": x.get("construction_type", "unknown"),
                    "synthetic": x.get("construction_type") != "public_case_rewritten",
                    "review_status": x.get("review_status", x.get("quality_status", "accepted")),
                    "allowed_usage": ["skill_construction", "development_validation"],
                    "forbidden_usage": ["formal_test", "independent_holdout"],
                    "multi_turn": bool(x.get("conversation")), "data_role": "unassigned"})
    for x in rows(S37):
        out.append({**x, "source_dataset": "stage_3_7_dual_judge_accepted",
                    "source_type": "controlled_synthetic", "review_status": "dual_judge_accepted",
                    "data_role": roles[x["case_id"]]})
    return out, {"dev_count": len(rows(DEV)), "stage37_count": len(rows(S37)),
                 "formal_test_read": False, "validation_read": False, "holdout_read": False}


def relevance(skill: str, case: dict) -> int:
    text = case.get("text", "")
    typ = case.get("fraud_type", "")
    score = 0
    if skill == "LIB-SK-001":
        score = 5 + (3 if case["label"] in {"normal", "insufficient"} else 0) + (2 if case.get("difficulty", "").lower() == "hard" else 0)
    elif skill == "LIB-SK-002":
        score = 8 if typ in {"impersonated_customer_service", "impersonated_acquaintance_or_leader", "impersonated_law_enforcement", "ai_impersonation"} else 0
        score += sum(w in text for w in ["冒充", "客服", "领导", "亲友", "官方", "核验", "身份"])
    elif skill == "LIB-SK-003":
        score = 8 if typ in {"fake_investment", "task_rebate", "loan_or_credit", "ticket_game_virtual_goods"} else 0
        score += sum(w in text for w in ["返利", "投资", "收益", "贷款", "解冻", "保证金", "缴费", "付款", "交易平台"])
    elif skill == "LIB-SK-004":
        score = 8 if typ in {"phishing_or_account_takeover", "impersonated_customer_service"} else 0
        score += sum(w in text for w in ["验证码", "密码", "远程", "共享屏幕", "链接", "软件", "陌生账户"])
    elif skill == "LIB-SK-005":
        score = 8 if case.get("multi_turn") or case.get("conversation") or case.get("multi_actor") else 0
        score += 4 if case.get("gap_id") == "multi_turn_role_attribution" else 0
        score += sum(w in text for w in ["前面", "后来", "多轮", "他说", "提醒"])
    else:
        score = 10 if case.get("gap_id") == "active_transaction_signal_fusion" else 0
        score += 3 * bool(case.get("transaction_context")) + 3 * bool(case.get("terminal_risk_signals"))
        score += sum(w in text for w in ["模拟信号", "收款人", "转账", "新设备", "金额", "屏幕共享"])
    return score


def assign(cases: list[dict]) -> tuple[dict[str, list[dict]], list[dict]]:
    selected, assignments = {}, []
    quotas = {"fraud": 8, "normal": 4, "insufficient": 3}
    for skill in SKILLS:
        chosen = []
        for label, limit in quotas.items():
            pool = sorted((x for x in cases if x["label"] == label and relevance(skill, x) > 0),
                          key=lambda x: (-relevance(skill, x), x["case_id"]))
            # Prefer existing Stage 3.7 role isolation, then assign dev cases deterministically.
            chosen.extend(pool[:limit])
        unique = {x["case_id"]: x for x in chosen}
        chosen = list(unique.values())
        for case in chosen:
            role = case.get("data_role")
            if role == "unassigned":
                bucket = int(hashlib.sha256(case["case_id"].encode()).hexdigest()[:8], 16)
                role = "conflict_validation" if bucket % 5 == 0 else ("construction_support" if bucket % 3 == 0 else "development_validation")
            secondary = [s for s in SKILLS if s != skill and relevance(s, case) >= 8][:2]
            assignments.append({
                "case_id": case["case_id"], "primary_skill_id": skill,
                "secondary_skill_ids": secondary, "data_role": role,
                "label": case["label"], "fraud_type": case.get("fraud_type"),
                "difficulty": case.get("difficulty"), "multi_turn": bool(case.get("multi_turn")),
                "source_dataset": case["source_dataset"], "source_type": case["source_type"],
                "synthetic": case["synthetic"], "review_status": case["review_status"],
                "allowed_usage": case.get("allowed_usage", []), "forbidden_usage": case.get("forbidden_usage", []),
                "assignment_reason": f"与{SKILLS[skill][0]}的场景或风险行为匹配",
                "tested_boundary": {"fraud": "诈骗召回保护", "normal": "正常业务误报保护", "insufficient": "信息不足追问边界"}[case["label"]],
            })
        selected[skill] = chosen
    return selected, assignments


def content(skill: str) -> dict:
    common = {
        "LIB-SK-001": {
            "purpose": "以证据充分性区分诈骗、正常和信息不足，作为所有场景Skill的通用边界。",
            "app": ["证据冲突、风险词干扰或信息缺口导致三分类不稳定时"], "not": ["需要识别具体诈骗场景但尚未加载对应场景Skill时"],
            "required": ["text"], "optional": ["dialogue_turns", "verified_normal_signals"],
            "steps": ["先寻找转账、验证码、密码、远控、可疑链接或身份收款矛盾等决定性硬风险。", "无硬风险时检查官方渠道、本人确认、合规审批和主体一致等可独立验证的正常证据。", "诈骗与正常解释都不能闭环时输出insufficient，并指出缺失事实。"],
        },
        "LIB-SK-002": {
            "purpose": "识别身份冒充并要求通过原有、官方且独立的渠道核验身份和收款主体。",
            "app": ["对方以领导、亲友、客服、公检法或机构人员身份提出敏感要求时"], "not": ["不存在身份主张或身份与风险行为无关时"],
            "required": ["text", "claimed_identity"], "optional": ["payee_name", "official_channel_verification"],
            "steps": ["提取对方自称身份、联系方式和请求事项。", "检查是否催促绕过原有流程或要求保密。", "比较身份主体、业务主体与收款主体是否一致。", "要求通过原有联系人、官方App、官网电话、OA或线下渠道独立核验。"],
        },
        "LIB-SK-003": {
            "purpose": "识别以收益、返利、放款、解冻或交易便利为诱饵的资金闭环。",
            "app": ["出现收益承诺、先付款后返利、先缴费后放款或平台外付款时"], "not": ["仅有合法商品价格或经核验的正常费用时"],
            "required": ["text"], "optional": ["payment_sequence", "platform_guarantee", "payee_name"],
            "steps": ["提取利益承诺和资金流向。", "检查是否要求预付、垫资、刷流水、解冻或脱离平台。", "判断收益是否异常确定且无法由合规合同支持。", "资金诱导与陌生收款或身份矛盾形成闭环时提高风险。"],
        },
        "LIB-SK-004": {
            "purpose": "识别验证码、密码、远控、屏幕共享、钓鱼链接和未知App导致的账户接管风险。",
            "app": ["对方要求执行敏感账户或终端操作时"], "not": ["官方流程仅发送安全提醒且未要求泄露或代操作时"],
            "required": ["text"], "optional": ["terminal_risk_signals", "device_context", "login_context"],
            "steps": ["识别是否索要验证码、密码、支付口令。", "识别是否要求远控、共享屏幕、安装未知App或点击非官方链接。", "区分安全提醒中提到风险词与实际要求用户执行危险操作。", "敏感操作与异常登录、陌生收款组合时提升风险并建议暂停。"],
        },
        "LIB-SK-005": {
            "purpose": "按时间顺序累积多轮风险，明确说话者、行为执行者、风险对象和提醒者。",
            "app": ["存在多轮对话、多人转述、角色切换或后期风险升级时"], "not": ["单轮且角色、行为与对象完全明确时"],
            "required": ["text", "dialogue_turns"], "optional": ["timestamps", "actor_ids"],
            "steps": ["逐轮标注说话者、被描述对象、行为执行者和潜在受害者。", "按时间顺序记录引流、外链、敏感信息、远控和转账升级。", "区分正在实施的诈骗行为与客服、亲友或警方的反诈提醒。", "以后期决定性行为更新判断，但保留前序证据链。"],
        },
        "LIB-SK-006": {
            "purpose": "在交易发起前融合文本、交易、账户与终端模拟信号，输出受控干预建议。",
            "app": ["用户发起交易或出现终端、账户、收款人异常信号时"], "not": ["缺少交易或终端信号且只是一般文本咨询时"],
            "required": ["transaction_context"], "optional": ["text", "terminal_risk_signals", "account_risk_signals", "customer_history_features"],
            "steps": ["核验信号来源、时间和是否为比赛沙箱模拟字段。", "分别评估新收款人、金额偏离、主体不一致、新设备、远控和操作序列。", "至少两个相互独立信号与文本风险形成闭环时提升风险。", "单一弱信号优先提醒或加强认证，不自动阻断。", "高风险只输出建议暂停和转人工，由规则或人工决定高影响动作。"],
        },
    }[skill]
    return common


def build() -> dict:
    OUT.mkdir(parents=True, exist_ok=True); REPORT.mkdir(parents=True, exist_ok=True)
    before = {"CAND-SK-007": digest(OLD007), "SK002": digest(SK002)}
    cases, access = normalize(); by_id = {x["case_id"]: x for x in cases}
    selected, assignments = assign(cases)
    library = []
    for skill, (name, category) in SKILLS.items():
        c = content(skill); own = [x for x in assignments if x["primary_skill_id"] == skill]
        ids = [x["case_id"] for x in own]; labels = Counter(x["label"] for x in own)
        source = Counter("synthetic" if x["synthetic"] else "authoritative_rewritten" for x in own)
        roles = defaultdict(list)
        for x in own: roles[x["data_role"]].append(x["case_id"])
        item = {
            "skill_id": skill, "version": "0.1.0", "status": "candidate", "display_name": name,
            "category": category, "purpose": c["purpose"],
            "project_role": "受控Skill演化中的候选银行风控能力；用于交易前识别、解释或干预建议，不是产品本体。",
            "lineage": {"derived_from_existing_skills": (["CAND-SK-007@0.3.0"] if skill == "LIB-SK-001" else ["SK002@2.0.0"] if skill == "LIB-SK-002" else []), "derived_from_experiments": ["stage_3_7"], "derived_from_case_ids": ids},
            "evidence_summary": {"total_support_cases": len(ids), "fraud_cases": labels["fraud"], "normal_cases": labels["normal"], "insufficient_cases": labels["insufficient"], "real_or_authoritative_cases": source["authoritative_rewritten"], "synthetic_cases": source["synthetic"], "hard_cases": sum(str(by_id[x].get("difficulty", "")).lower() == "hard" for x in ids), "multi_turn_cases": sum(bool(by_id[x].get("multi_turn") or by_id[x].get("conversation")) for x in ids)},
            "applicable_when": c["app"], "not_applicable_when": c["not"], "required_input_signals": c["required"], "optional_input_signals": c["optional"], "decision_steps": c["steps"],
            "positive_risk_signals": ["可验证的危险行为、异常资金流或相互印证的多源风险信号"], "counter_signals": ["官方原渠道核验成功", "身份、业务和收款主体一致", "不存在敏感操作或异常资金要求"],
            "normal_case_protection": ["风险关键词本身不等于诈骗；充分、可独立核验的正常证据不得被弱风险词覆盖。"],
            "insufficient_boundary": ["关键身份、渠道、收款主体或敏感操作信息缺失且诈骗与正常解释都合理时输出insufficient并追问。"],
            "fraud_recall_protection": ["明确索要验证码、密码、远控、陌生账户付款或高收益资金闭环时不得因正常措辞降级。"],
            "multi_turn_guidance": ["按时间顺序和角色累积证据，以后期决定性行为更新风险。"],
            "follow_up_questions": ["能否通过原有官方渠道独立核验身份和业务？", "是否要求提供验证码、共享屏幕、安装软件或向陌生账户付款？"],
            "risk_level_guidance": ["单一弱信号不直接定高风险；多个独立信号形成闭环或出现硬风险行为时升级。"],
            "recommended_business_actions": {"low": ["放行并留痕"], "medium": ["情境化提醒", "针对性追问", "加强认证"], "high": ["建议暂停交易", "转人工核验", "保存证据"]},
            "prohibited_actions": ["不得由生成式模型单独冻结账户或实施不可逆处置", "不得声称读取未经授权的真实短信或银行内部数据"],
            "conflicts_with": [x for x in SKILLS if x != skill], "conflict_resolution": ["硬风险行为优先于关键词；充分正常证据保护；不确定时追问；单次按需加载1至3个Skill。"],
            "router_metadata": {"route_when": c["app"], "do_not_route_when": c["not"], "priority": int(skill[-1]), "required_fields": c["required"]},
            "support_case_ids": ids, "construction_case_ids": roles["construction_support"], "development_case_ids": roles["development_validation"], "conflict_case_ids": roles["conflict_validation"],
            "known_risks": ["候选Skill可能与其他Skill产生提示干扰，必须在下一阶段比较Base、全加载和按需加载。"],
            "known_limitations": ["案例为开发或合成材料，尚未经过正式封存集验证。"],
            "forbidden_claims": ["已生产部署", "已通过正式测试", "可替代银行规则或人工审批"],
            "approval_status": "not_approved", "formal_test_validated": False, "production_ready": False,
            "version_history": [{"version": "0.1.0", "change": "initial competition candidate"}],
        }
        dump(OUT / f"{skill.replace('-', '_')}.json", item); library.append(item)
    dump_lines(OUT / "skill_case_assignments.jsonl", assignments)
    pairs = [{"skill_a": a, "skill_b": b, "can_co_load": True, "resolution": "按输入信号路由；硬风险优先，充分正常证据保护，最多加载3个Skill。"} for i, a in enumerate(SKILLS) for b in list(SKILLS)[i + 1:]]
    dump(OUT / "skill_relationship_matrix.json", {"max_skills_per_request": 3, "default_load_all": False, "pairs": pairs})
    coverage = {x["skill_id"]: x["evidence_summary"] for x in library}
    uncovered = [{"skill_id": s["skill_id"], "missing": [k for k, minimum in (("fraud_cases", 5), ("normal_cases", 3), ("insufficient_cases", 2)) if s["evidence_summary"][k] < minimum], "status": "evidence_insufficient" if any(s["evidence_summary"][k] < m for k, m in (("fraud_cases", 5), ("normal_cases", 3), ("insufficient_cases", 2))) else "minimum_met"} for s in library]
    after = {"CAND-SK-007": digest(OLD007), "SK002": digest(SK002)}
    checks = {
        "exactly_six": len(library) == 6, "unique_ids": len({x["skill_id"] for x in library}) == 6,
        "required_fields": all(all(k in x for k in REQUIRED) for x in library),
        "all_case_ids_exist": all(i in by_id for x in library for i in x["support_case_ids"]),
        "formal_test_excluded": access["formal_test_read"] is False,
        "role_isolation": all(not (set(x["construction_case_ids"]) & set(x["development_case_ids"])) for x in library),
        "global_role_consistency": all(len({x["data_role"] for x in assignments if x["case_id"] == case_id}) == 1 for case_id in {x["case_id"] for x in assignments}),
        "all_candidate": all(x["status"] == "candidate" for x in library),
        "not_formal_validated": all(not x["formal_test_validated"] for x in library),
        "not_production_ready": all(not x["production_ready"] for x in library),
        "high_impact_boundary": all(any("生成式模型单独冻结" in y for y in x["prohibited_actions"]) for x in library),
        "source_skill_hashes_unchanged": before == after, "challenger_called": False,
        "external_api_called": False, "accepted_skill_created": False,
    }
    manifest = {"stage": "3.8.1", "status": "completed" if all(v is True or v is False and k in {"challenger_called", "external_api_called", "accepted_skill_created"} for k, v in checks.items()) else "failed_quality_gate", "skill_count": 6, "candidate_count": 6, "accepted_count": 0, "coverage": coverage, "quality_checks": checks}
    dump(OUT / "skill_library_manifest.json", manifest)
    dataset_note = "仓库中的174条五模型银标集合跨越多个数据分区；为保持正式测试隔离，本阶段没有整包打开或使用它，仅使用明确的120条dev与43条3.7双评审通过案例。"
    dump(OUT / "data_usage_manifest.json", {**access, "usable_case_count": len(cases), "authoritative_rewritten": sum(not x["synthetic"] for x in cases), "synthetic": sum(x["synthetic"] for x in cases), "requested_174_explanation": dataset_note, "source_skill_hashes_before": before, "source_skill_hashes_after": after, "test_paths_opened_by_builder": []})
    dump(OUT / "uncovered_requirements.json", uncovered)
    shared = Counter(y for x in assignments for y in [x["case_id"]]); shared_n = sum(v > 1 for v in shared.values())
    docs = {
        "SKILL_LIBRARY_CONSTRUCTION_REPORT": {"result": "6个比赛版候选Skill已建立，尚未证明有效", "usable_cases": len(cases), "requested_174_explanation": dataset_note, "coverage": coverage, "uncovered": uncovered},
        "SKILL_CASE_COVERAGE_REPORT": {"available": access, "authoritative_rewritten": sum(not x["synthetic"] for x in cases), "synthetic": sum(x["synthetic"] for x in cases), "shared_case_count": shared_n, "coverage": coverage},
        "SKILL_BOUNDARY_AND_CONFLICT_REPORT": {"default_load_all": False, "max_loaded": 3, "pair_count": len(pairs), "principles": ["LIB-SK-001负责通用边界", "LIB-SK-005负责时间和角色", "LIB-SK-006负责交易前多源信号", "场景证据由002至004补充"]},
        "DATA_REUSE_AND_ISOLATION_AUDIT": {**access, "requested_174_explanation": dataset_note, "api_called": False, "challenger_called": False, "source_hashes_unchanged": before == after, "formal_claim": "公开真实案例改写不等于原始真实聊天或银行内部交易"},
        "NEXT_VALIDATION_PLAN": {"ready_for_small_development_validation": True, "compare": ["Base", "All-Skill", "Router-Skill"], "priority": ["LIB-SK-006", "LIB-SK-005", "LIB-SK-001"], "formal_test_remains_sealed": True},
    }
    for name, value in docs.items():
        (REPORT / f"{name}.md").write_text("# " + name.replace("_", " ") + "\n\n```json\n" + json.dumps(value, ensure_ascii=False, indent=2) + "\n```\n", encoding="utf-8")
    if not all(checks.values()):
        false_expected = {"challenger_called", "external_api_called", "accepted_skill_created"}
        failures = [k for k, v in checks.items() if (k in false_expected and v is not False) or (k not in false_expected and v is not True)]
        if failures: raise RuntimeError("quality gate failed: " + ",".join(failures))
    return manifest


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False, indent=2))
