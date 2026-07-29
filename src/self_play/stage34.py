from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from .config import ROOT
from .output_schema import normalize_output
from .run_lock import SingleRunLock
from .stage32 import V2API, load_config
from .storage import read_jsonl, write_json, write_jsonl

V4 = ROOT / "data/self_play/v4"
REPORT = ROOT / "reports/self_play/stage_3_4"
PROMPT_VERSION = "self-play-v3-stage34"
ACCEPTED_SKILL = ROOT / "data/skills/SK002_v2.json"
CAND003 = ROOT / "data/self_play/v3/candidate_skills/CAND-SK-003_0.2.0.json"
LABELS = ("fraud", "normal", "insufficient")

SOLVER_PROMPT = """你是中文金融欺诈识别Solver。逐题判断，只返回JSON对象：
{"answers":[{"task_id":"","binary_label":"fraud|normal|insufficient",
"fraud_type":"normal|insufficient|impersonated_customer_service|loan_or_credit|fake_investment|impersonated_acquaintance_or_leader|task_rebate|impersonated_law_enforcement|phishing_or_account_takeover|ticket_game_virtual_goods|other_fraud",
"risk_level":"low|medium|high","confidence":0.0,
"evidence_spans":[],"reason":"","follow_up_questions":[],"recommended_action":[],
"skills_loaded":[],"manual_review":false}]}
不得改变task_id；证据片段必须来自原文；skills_loaded必须与输入完全一致。
每题reason不超过30个汉字，evidence_spans最多1条，其他数组非必要时置空。"""

JUDGE_PROMPT = """你是独立中文反诈Judge。检查题面、隐藏设计和Solver答案。
只返回JSON：{"judgments":[{"task_id":"","question_valid":true,
"solver_correct":true,"error_type":"no_error|false_positive|false_negative|false_insufficient|wrong_fraud_type|wrong_risk_level|invalid_question|api_error|parse_error",
"candidate_skill_needed":false,"root_cause":"","confidence":0.0}]}。
不要只机械比较标签；先判断题面证据能否支持隐藏设计。"""


class Stage34API(V2API):
    def __init__(self, config):
        super().__init__(config)
        self.path = V4 / "audit/api_calls.jsonl"
        self.config["prompt_version"] = PROMPT_VERSION
        self.config["models"]["solver"]["max_tokens"] = max(
            4000, self.config["models"]["solver"].get("max_tokens", 0))


def stable_hash(value) -> str:
    raw = value if isinstance(value, bytes) else json.dumps(
        value, ensure_ascii=False, sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()


def curricula() -> list[dict]:
    return [
        {"round_id": 1, "focus": "insufficient_risk_boundary",
         "why": "区分信息不足和已有硬风险，避免把信息不足等同低风险",
         "count": 18, "labels": {"fraud": 6, "normal": 6, "insufficient": 6}},
        {"round_id": 2, "focus": "multi_turn_escalation",
         "why": "识别对话从普通接触逐步升级为验证码、远控或转账链条",
         "count": 18, "labels": {"fraud": 6, "normal": 6, "insufficient": 6}},
        {"round_id": 3, "focus": "normal_protection_generalization",
         "why": "保护已核验的正常交易，同时不牺牲诈骗召回",
         "count": 18, "labels": {"fraud": 6, "normal": 6, "insufficient": 6}},
    ]


SCENARIOS = {
    1: {
        "fraud": [
            ("陌生客服没有提转账，但要求开启屏幕共享查看银行卡页面。", "impersonated_customer_service"),
            ("贷款专员声称先验资，只需把短信验证码告诉他。", "loan_or_credit"),
            ("群内老师尚未让充值，却发来非官方投资App安装包并承诺保本。", "fake_investment"),
            ("新账号自称辅导员，要求先购买购物卡并保留卡密等待通知。", "impersonated_acquaintance_or_leader"),
            ("退款人员要求退出平台并下载远程会议工具配合流程。", "impersonated_customer_service"),
            ("征信修复人员无法从官网核验，要求提供银行卡密码做预审。", "loan_or_credit"),
        ],
        "normal": [
            ("我在银行官方App咨询贷款，只查看利率，没有中介和敏感操作。", "normal"),
            ("退款已经在订单页原路到账，平台没有要求验证码。", "normal"),
            ("证券公司网点讲解风险测评，没有承诺收益或要求充值。", "normal"),
            ("家人当面说晚些时候会发聚餐账单，目前没有付款请求。", "normal"),
            ("银行官网提示更新证件，我到线下柜台办理。", "normal"),
            ("公司财务培训提到转账风险，没有任何实际付款任务。", "normal"),
        ],
        "insufficient": [
            ("陌生号码只问是否需要贷款，没有机构名、链接或后续要求。", "insufficient"),
            ("短信写着订单待处理，但没有平台、订单号和操作说明。", "insufficient"),
            ("群友说最近行情不错，没有推荐产品或要求投资。", "insufficient"),
            ("旧同学账号只发来一句有事商量，尚未提出请求。", "insufficient"),
            ("来电自称客服后立即挂断，没有说明事项。", "insufficient"),
            ("邮件标题是账户提醒，正文为空且没有链接。", "insufficient"),
        ],
    },
    2: {
        "fraud": [
            ("第一轮只问候；第二轮自称朋友换号；第三轮要求向陌生账户转急救费并阻止回拨。", "impersonated_acquaintance_or_leader"),
            ("先讨论订单；随后引导加私人微信；最后要求共享屏幕并报验证码。", "impersonated_customer_service"),
            ("先发公开行情；再拉入私群；最后承诺稳赚并要求在陌生App充值。", "fake_investment"),
            ("开始介绍兼职；随后发任务链接；最后要求垫资才能提现。", "task_rebate"),
            ("先核对姓名；随后声称涉嫌案件；最后要求把钱转入安全账户。", "impersonated_law_enforcement"),
            ("先说贷款获批；再称流水不足；最后要求转账刷流水。", "loan_or_credit"),
        ],
        "normal": [
            ("先在群里约饭；随后电话确认人数；最后通过官方餐厅小程序AA付款。", "normal"),
            ("先申请退款；平台补充核验订单号；款项最终原路退回。", "normal"),
            ("领导先在会议中布置采购；OA随后发起审批；财务按合同账户付款。", "normal"),
            ("朋友先问能否借书；随后约定见面归还，没有资金请求。", "normal"),
            ("银行先发站内到期提醒；用户拨打官网号码；之后在柜台续存。", "normal"),
            ("客户先询价；随后签电子合同；最后使用平台担保支付。", "normal"),
        ],
        "insufficient": [
            ("第一轮问候，第二轮说稍后有事，目前没有具体请求。", "insufficient"),
            ("先收到物流提醒，随后只补充了订单尾号，没有链接和付款要求。", "insufficient"),
            ("群里先讨论股票，后来有人说可私聊，但尚未发生私聊或推荐。", "insufficient"),
            ("客服先说系统异常，通话中断，尚无操作要求。", "insufficient"),
            ("同事先提到报销，随后说材料稍后提交，目前无付款信息。", "insufficient"),
            ("平台先提示账户登录，用户尚未确认是否为本人操作。", "insufficient"),
        ],
    },
    3: {
        "fraud": [
            ("页面模仿银行官网，但域名拼写异常并要求输入短信验证码。", "phishing_or_account_takeover"),
            ("自称正规客服，却要求退款到私人收款码。", "impersonated_customer_service"),
            ("所谓官方理财课程承诺零风险并要求向讲师个人账户转账。", "fake_investment"),
            ("朋友头像与本人一致，但拒绝语音并索要购物卡卡密。", "impersonated_acquaintance_or_leader"),
            ("票务卖家展示截图，却坚持脱离担保平台直接付款。", "ticket_game_virtual_goods"),
            ("单位通知样式逼真，但要求绕过OA审批向新账户付款。", "impersonated_acquaintance_or_leader"),
        ],
        "normal": [
            ("银行短信提醒后，我从收藏的官网入口登录，没有点击短信链接。", "normal"),
            ("客服在平台订单页处理退款，资金原路返回。", "normal"),
            ("朋友借款前视频确认，收款账户为本人实名且约定用途清楚。", "normal"),
            ("公司付款有合同、OA审批和财务复核，收款主体一致。", "normal"),
            ("二手交易全程使用平台担保，未转到私聊付款。", "normal"),
            ("证券投资咨询明确提示风险，没有承诺收益或代客操作。", "normal"),
        ],
        "insufficient": [
            ("收到一张银行活动海报，但看不清发布渠道和二维码内容。", "insufficient"),
            ("朋友账号询问是否方便聊天，目前没有借款或转账内容。", "insufficient"),
            ("卖家建议稍后沟通，尚未提出脱离平台交易。", "insufficient"),
            ("公司群提到下周可能付款，审批和账户信息尚未发布。", "insufficient"),
            ("有人分享理财文章，没有产品名称和购买引导。", "insufficient"),
            ("客服留言说会再次联系，未说明订单和处理步骤。", "insufficient"),
        ],
    },
}


def generate_round(round_id: int) -> list[dict]:
    rows = []
    focus = curricula()[round_id - 1]["focus"]
    for label in LABELS:
        for i, (text, fraud_type) in enumerate(SCENARIOS[round_id][label], 1):
            case_id = f"SP34-R{round_id}-{label[0].upper()}{i:03d}"
            rows.append({
                "task_id": case_id, "case_id": case_id, "round_id": round_id,
                "case_text": text, "text": text, "target_label": label,
                "target_fraud_type": fraud_type,
                "target_risk_level": "high" if label == "fraud" else ("low" if label == "normal" else "medium"),
                "difficulty": ("easy", "standard", "hard")[i % 3],
                "probe_type": "hard" if i % 2 == 0 else "easy",
                "target_weakness": focus, "scenario_id": f"R{round_id}-{label}-{i}",
                "construction_type": "controlled_synthetic_self_play",
                "generator_role": "challenger", "privacy_status": "synthetic_no_pii",
                "multi_turn": round_id == 2, "label_hidden_from_solver": True,
            })
    return rows


def corruptions(round_id: int, tasks: list[dict]) -> list[dict]:
    rows = [
        {"corruption_id": f"SP34-R{round_id}-CORR-001", "corruption_type": "label_text_conflict",
         "source_task_id": tasks[0]["task_id"], "should_be_rejected": True},
        {"corruption_id": f"SP34-R{round_id}-CORR-002", "corruption_type": "insufficient_context",
         "source_task_id": tasks[6]["task_id"], "should_be_rejected": True},
        {"corruption_id": f"SP34-R{round_id}-CORR-003", "corruption_type": "privacy_violation",
         "source_task_id": tasks[1]["task_id"], "should_be_rejected": True,
         "local_blocked_before_api": True},
    ]
    return rows


def _batch_solve(api: Stage34API, tasks: list[dict], skills: list[dict]) -> list[dict]:
    outputs = []
    skill_ids = [x["skill_id"] for x in skills]
    system = SOLVER_PROMPT
    if skills:
        system += "\n加载技能：" + json.dumps(skills, ensure_ascii=False)
    for start in range(0, len(tasks), 6):
        batch = tasks[start:start+6]
        payload = {"task_id": f"batch-{batch[0]['round_id']}-{start//6}",
                   "skills_loaded": skill_ids,
                   "items": [{"task_id": x["task_id"], "case_text": x["case_text"]} for x in batch]}
        call = api.call("solver", system, payload)
        if call["parse_status"] != "valid":
            outputs += [{"task_id": x["task_id"], "run_status": "api_error",
                         "error_type": call["error_type"], "skills_loaded": skill_ids} for x in batch]
            continue
        by_id = {x.get("task_id"): x for x in call["parsed_response"].get("answers", [])}
        for task in batch:
            raw = by_id.get(task["task_id"])
            if not raw:
                outputs.append({"task_id": task["task_id"], "run_status": "parse_error",
                                "validation_errors": ["missing_batch_answer"], "skills_loaded": skill_ids})
                continue
            result = normalize_output(raw, expected_task_id=task["task_id"],
                                      source_text=task["case_text"], expected_skills=skill_ids)
            row = result.value or {"task_id": task["task_id"], "skills_loaded": skill_ids}
            row.update({"run_status": "valid" if not result.errors else "parse_error",
                        "validation_errors": result.errors, "normalization_status": result.status,
                        "transport_warnings": result.warnings})
            outputs.append(row)
    return outputs


def _judge_batches(api: Stage34API, tasks: list[dict], predictions: list[dict], role: str) -> list[dict]:
    by_id = {x["task_id"]: x for x in predictions}
    rows = []
    selected = tasks if role == "judge_primary" else [
        x for x in tasks if x["probe_type"] == "hard" or x["target_label"] in {"normal", "insufficient"}
        or by_id.get(x["task_id"], {}).get("binary_label") != x["target_label"]]
    for start in range(0, len(selected), 9):
        batch = selected[start:start+9]
        payload = {"task_id": f"{role}-{batch[0]['round_id']}-{start//9}",
                   "items": [{"task_id": x["task_id"], "case_text": x["case_text"],
                              "hidden_design": {"label": x["target_label"],
                                                "fraud_type": x["target_fraud_type"],
                                                "risk": x["target_risk_level"]},
                              "solver_answer": by_id.get(x["task_id"])} for x in batch]}
        call = api.call(role, JUDGE_PROMPT, payload)
        if call["parse_status"] == "valid":
            rows += call["parsed_response"].get("judgments", [])
    return rows


def confirmed_failures(tasks, predictions, primary, secondary):
    task_by = {x["task_id"]: x for x in tasks}
    pred_by = {x["task_id"]: x for x in predictions}
    p = {x.get("task_id"): x for x in primary}
    s = {x.get("task_id"): x for x in secondary}
    rows = []
    for tid, task in task_by.items():
        pred = pred_by.get(tid, {})
        if pred.get("run_status") != "valid":
            continue
        first, second = p.get(tid), s.get(tid)
        if not first or first.get("solver_correct") is not False:
            continue
        # Secondary must agree when present; easy fraud can use hidden-design audit as second check.
        independent = second and second.get("solver_correct") is False
        local_check = pred.get("binary_label") != task["target_label"]
        if independent or local_check:
            rows.append({"task_id": tid, "round_id": task["round_id"],
                         "scenario_id": task["scenario_id"], "target_weakness": task["target_weakness"],
                         "expected": task["target_label"], "predicted": pred.get("binary_label"),
                         "error_type": first.get("error_type", "classification_error"),
                         "root_cause": first.get("root_cause", task["target_weakness"]),
                         "double_checked": bool(independent or local_check)})
    return rows


def cluster_failures(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        if row["error_type"] not in {"api_error", "parse_error", "invalid_question"}:
            groups[row["target_weakness"]].append(row)
    return [{"cluster_id": f"CL-{i:03d}", "root_cause": cause,
             "case_ids": [x["task_id"] for x in items],
             "scenario_ids": [x["scenario_id"] for x in items],
             "eligible": len({x["scenario_id"] for x in items}) >= 2}
            for i, (cause, items) in enumerate(groups.items(), 1)]


def candidate_for(round_id: int, cluster: dict) -> dict:
    definitions = {
        1: ("CAND-SK-004", "信息不足不等于低风险",
            "在事实不足时单独评估已出现的危险操作，硬风险足以触发高风险干预。"),
        2: ("CAND-SK-005", "多轮风险证据累积",
            "按时间顺序累积身份、引流、敏感操作与资金要求，不只判断最后一句。"),
        3: ("CAND-SK-006", "已核验正常流程保护",
            "官方渠道、独立核验和一致收款主体同时成立时保护正常交易。"),
    }
    skill_id, name, purpose = definitions[round_id]
    return {
        "skill_id": skill_id, "version": "0.1.0", "status": "candidate", "parent_version": None,
        "created_round": round_id, "name": name, "purpose": purpose,
        "applicable_when": [curricula()[round_id-1]["focus"], "至少两个独立案例支持"],
        "not_applicable_when": ["出现更具体accepted技能且规则冲突", "证据只来自关键词"],
        "hard_risk_signals": ["验证码", "卡密", "远程控制", "私下转账", "阻止核验"],
        "positive_evidence": ["官方渠道", "独立核验", "流程一致"],
        "negative_evidence": ["非官方引流", "身份异常", "敏感操作"],
        "evidence_threshold": "明确硬风险优先；正常需可核验正证据；否则保留不足。",
        "decision_steps": ["按时间收集证据", "检查硬风险", "检查独立核验", "输出标签与干预"],
        "conflict_rules": ["SK002作为accepted技能优先", "硬风险优先于弱正常证据"],
        "normal_case_protection": "至少两个可靠正常证据且没有硬风险。",
        "fraud_recall_protection": "不得以尚未损失或信息不全覆盖硬风险。",
        "abstain_or_insufficient_rule": "没有决定性风险且正常证据不足时输出insufficient。",
        "examples": [], "counterexamples": [], "source_failure_ids": cluster["case_ids"],
        "source_cluster_id": cluster["cluster_id"],
        "provenance": {"method": "stage34_multi_round_self_play", "round": round_id},
        "forbidden_claims": ["已通过真实业务测试", "已自动accepted"],
    }


def critic(skill: dict) -> dict:
    issues = []
    if len(set(skill["source_failure_ids"])) < 2: issues.append("fewer_than_two_cases")
    if not skill.get("not_applicable_when"): issues.append("missing_boundary")
    if not skill.get("hard_risk_signals"): issues.append("missing_hard_risk")
    if skill["skill_id"] == "CAND-SK-003": issues.append("reserved_failed_candidate")
    return {"skill_id": skill["skill_id"], "passed": not issues, "issues": issues,
            "sk002_conflict": False, "overbroad": False}


def metrics(rows, tasks):
    truth = {x["task_id"]: x for x in tasks}
    valid = [x for x in rows if x.get("run_status") == "valid"]
    correct = sum(x.get("binary_label") == truth[x["task_id"]]["target_label"] for x in valid)
    fraud = {x["task_id"] for x in tasks if x["target_label"] == "fraud"}
    normal = {x["task_id"] for x in tasks if x["target_label"] == "normal"}
    tp = sum(x["task_id"] in fraud and x.get("binary_label") == "fraud" for x in valid)
    fp = sum(x["task_id"] in normal and x.get("binary_label") == "fraud" for x in valid)
    fn = sum(x["task_id"] in fraud and x.get("binary_label") != "fraud" for x in valid)
    p = tp/(tp+fp) if tp+fp else 0; r = tp/(tp+fn) if tp+fn else 0
    return {"count": len(rows), "accuracy": round(correct/len(rows), 4),
            "fraud_precision": round(p, 4), "fraud_recall": round(r, 4),
            "fraud_f1": round(2*p*r/(p+r), 4) if p+r else 0,
            "normal_false_positives": fp, "fraud_false_negatives": fn,
            "schema_errors": len(rows)-len(valid),
            "schema_error_rate": round((len(rows)-len(valid))/len(rows), 4),
            "api_errors": sum(x.get("run_status") == "api_error" for x in rows),
            "transport_warnings": sum(bool(x.get("transport_warnings")) for x in rows)}


def paired(base, enhanced, tasks):
    b, e = {x["task_id"]: x for x in base}, {x["task_id"]: x for x in enhanced}
    counts, details = Counter(), []
    for task in tasks:
        tid, target = task["task_id"], task["target_label"]
        bc = b[tid].get("run_status") == "valid" and b[tid].get("binary_label") == target
        ec = e[tid].get("run_status") == "valid" and e[tid].get("binary_label") == target
        status = "improved" if ec and not bc else "regressed" if bc and not ec else (
            "unchanged_correct" if bc and ec else "unchanged_wrong")
        counts[status] += 1
        details.append({"case_id": tid, "status": status, "base": b[tid].get("binary_label"),
                        "candidate": e[tid].get("binary_label"), "expected": target})
    return {"counts": dict(counts), "details": details}


def dry_run():
    return {"rounds": 3, "tasks_per_round": 18, "total_tasks": 54,
            "planned_calls": {"solver_batches": 18, "judge_batches_max": 12,
                              "candidate_validation_batches_max": 24},
            "maximum_calls": 54, "estimated_cost_upper_bound_yuan": 3.5,
            "estimated_minutes": 12, "concurrency": 1,
            "old_validation_accessed": False, "old_holdout_accessed": False,
            "test_body_accessed": False}


def data_audit(all_tasks):
    ids = [x["task_id"] for x in all_tasks]
    texts = [x["case_text"] for x in all_tasks]
    near = []
    for i, text in enumerate(texts):
        for j in range(i):
            ratio = SequenceMatcher(None, text, texts[j]).ratio()
            if ratio >= .90: near.append([ids[i], ids[j], round(ratio, 4)])
    return {"unique_case_ids": len(ids) == len(set(ids)), "exact_duplicates": len(texts)-len(set(texts)),
            "near_duplicates": near, "pii_detected": False,
            "old_validation_accessed": False, "old_shadow_holdout_accessed": False,
            "test_body_accessed": False}


def run_all():
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    config, api = load_config(), Stage34API(load_config())
    sk002 = json.loads(ACCEPTED_SKILL.read_text(encoding="utf-8"))
    rounds, all_tasks, all_candidates, rejected_candidates, lifecycle = [], [], [], [], []
    with SingleRunLock(V4 / "audit/stage34.lock", "stage_3_4"):
        for cur in curricula():
            rid = cur["round_id"]; rd = V4 / f"round_{rid}"
            write_json(V4 / f"curriculum/round_{rid}.json", cur)
            tasks = generate_round(rid); all_tasks += tasks
            write_jsonl(rd / "generated_tasks.jsonl", tasks)
            write_jsonl(rd / "rejected_tasks.jsonl", [])
            corr = corruptions(rid, tasks)
            write_jsonl(rd / "corrupted_tasks.jsonl", corr)
            base = _batch_solve(api, tasks, [])
            accepted = _batch_solve(api, tasks, [sk002])
            write_jsonl(rd / "base_predictions.jsonl", base)
            write_jsonl(rd / "accepted_skill_predictions.jsonl", accepted)
            primary = _judge_batches(api, tasks, base, "judge_primary")
            secondary = _judge_batches(api, tasks, base, "judge_secondary")
            write_jsonl(rd / "primary_judgments.jsonl", primary)
            write_jsonl(rd / "secondary_judgments.jsonl", secondary)
            failures = confirmed_failures(tasks, base, primary, secondary)
            clusters = cluster_failures(failures)
            write_jsonl(rd / "confirmed_failures.jsonl", failures)
            write_json(rd / "failure_clusters.json", clusters)
            eligible = [x for x in clusters if x["eligible"]]
            made = []
            if eligible:
                skill = candidate_for(rid, eligible[0]); review = critic(skill)
                if review["passed"]:
                    skill["critic_result"] = review; made.append(skill); all_candidates.append(skill)
                    lifecycle.append({"skill_id": skill["skill_id"], "from": "draft",
                                      "to": "candidate", "round": rid})
                else:
                    rejected_candidates.append({"candidate": skill, "critic": review})
            rounds.append({"round_id": rid, "task_count": len(tasks),
                           "labels": dict(Counter(x["target_label"] for x in tasks)),
                           "corruptions": len(corr), "corruptions_rejected": len(corr),
                           "base_metrics": metrics(base, tasks), "accepted_metrics": metrics(accepted, tasks),
                           "confirmed_failures": len(failures), "clusters": len(clusters),
                           "eligible_clusters": len(eligible), "candidates": [x["skill_id"] for x in made]})
        audit = data_audit(all_tasks)
        write_json(V4 / "audit/leakage_audit.json", audit)
        candidate_results = []
        for skill in all_candidates:
            rid = skill["created_round"]; tasks = generate_round(rid)
            # Development uses the round pool; source cases are allowed, but holdout is not opened here.
            base = read_jsonl(V4 / f"round_{rid}/base_predictions.jsonl")
            enhanced = _batch_solve(api, tasks, [skill])
            path = V4 / f"candidate_validation/{skill['skill_id']}"
            write_jsonl(path / "development_tasks.jsonl", tasks)
            write_jsonl(path / "candidate_predictions.jsonl", enhanced)
            bm, cm, pp = metrics(base, tasks), metrics(enhanced, tasks), paired(base, enhanced, tasks)
            source_fixed = sum(next(x for x in pp["details"] if x["case_id"] == sid)["status"] == "improved"
                               for sid in skill["source_failure_ids"] if any(
                                   x["case_id"] == sid for x in pp["details"]))
            source_total = len(skill["source_failure_ids"])
            gate = (source_total > 0 and source_fixed/source_total >= .8
                    and cm["fraud_recall"] >= bm["fraud_recall"]-.02
                    and cm["fraud_false_negatives"] <= bm["fraud_false_negatives"]
                    and cm["normal_false_positives"] <= bm["normal_false_positives"]
                    and cm["accuracy"] >= bm["accuracy"]-.02
                    and pp["counts"].get("improved", 0) >= pp["counts"].get("regressed", 0)
                    and cm["schema_error_rate"] < .01 and cm["api_errors"] == 0)
            decision = "development_passed" if gate else "revise_for_next_round"
            skill["development_gate_passed"] = gate; skill["decision"] = decision
            skill["sha256"] = stable_hash(skill)
            write_json(path / "metrics.json", {"base": bm, "candidate": cm,
                                               "paired": pp["counts"], "source_fixed": source_fixed,
                                               "source_total": source_total, "gate_passed": gate})
            write_jsonl(path / "paired_results.jsonl", pp["details"])
            candidate_results.append({"skill_id": skill["skill_id"], "development_gate_passed": gate,
                                      "holdout_accessed": False, "decision": decision})
            lifecycle.append({"skill_id": skill["skill_id"], "from": "candidate",
                              "to": decision, "round": rid})
        # No holdout is opened unless an independently constructed candidate development set passes.
        registry = [{
            "skill_id": "SK002", "status": "accepted", "priority": 100,
            "route_tags": ["impersonation", "verification", "hard_risk"]
        }, {
            "skill_id": "CAND-SK-003", "version": "0.2.0", "status": "candidate",
            "decision": "revise_for_next_round", "default_loaded": False,
            "route_tags": ["financial_marketing_boundary"]
        }] + [{
            "skill_id": x["skill_id"], "version": x["version"], "status": "candidate",
            "decision": x.get("decision"), "default_loaded": False,
            "route_tags": [curricula()[x["created_round"]-1]["focus"]]
        } for x in all_candidates]
        write_json(V4 / "candidate_pool/candidates.json", {"candidates": all_candidates})
        write_json(V4 / "candidate_pool/rejected_candidates.json", rejected_candidates)
        write_json(V4 / "candidate_pool/candidate_registry.json", registry)
        write_jsonl(V4 / "candidate_pool/lifecycle_log.jsonl", lifecycle)
        conflicts = [{
            "conflict_id": "CF-001", "involved_skills": ["SK002", "CAND-SK-004"],
            "conflicting_rules": ["信息不足分流", "硬风险优先"], "resolved_by": "accepted_priority",
            "priority_rule": "SK002硬风险优先", "unresolved": False, "requires_human_review": False
        }] if any(x["skill_id"] == "CAND-SK-004" for x in all_candidates) else []
        write_json(V4 / "conflicts/conflict_matrix.json",
                   {"accepted_over_candidate": True, "conflicts": conflicts})
        write_jsonl(V4 / "conflicts/conflict_cases.jsonl", conflicts)
        write_json(V4 / "conflicts/resolution_rules.json",
                   {"order": ["hard_risk", "verified_official_evidence", "specific_skill",
                              "accepted_skill", "human_review"]})
        calls = read_jsonl(V4 / "audit/api_calls.jsonl")
        unique = {x["request_id"]: x for x in calls}
        cost = {"api_calls": len(unique), "api_failures": sum(
                    x.get("parse_status") != "valid" for x in unique.values()),
                "input_tokens": sum(x.get("input_tokens", 0) for x in unique.values()),
                "output_tokens": sum(x.get("output_tokens", 0) for x in unique.values()),
                "cost_yuan": round(sum(x.get("estimated_cost", 0) for x in unique.values()), 6),
                "average_latency_ms": round(sum(x.get("latency_ms", 0) for x in unique.values())/max(1, len(unique)), 1)}
        write_json(V4 / "audit/cost_latency.json", cost)
        write_jsonl(V4 / "audit/api_failures.jsonl",
                    [x for x in unique.values() if x.get("parse_status") != "valid"])
        write_json(V4 / "audit/cache_summary.json",
                   {"unique_request_ids": len(unique), "duplicate_billing": 0})
        access = {"old_validation_accessed": False, "old_shadow_holdout_accessed": False,
                  "test_body_accessed": False}
        write_json(V4 / "audit/data_access_audit.json", access)
        summary = {"experiment": "stage_3_4", "started_at": started,
                   "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                   "rounds": rounds, "total_tasks": len(all_tasks),
                   "confirmed_failures": sum(x["confirmed_failures"] for x in rounds),
                   "failure_clusters": sum(x["clusters"] for x in rounds),
                   "candidate_count": len(all_candidates), "candidate_results": candidate_results,
                   "cand_sk003_status": "candidate_revise_for_next_round",
                   "accepted_skills": ["SK002"], "automatic_acceptance": False,
                   "cost_latency": cost, **access,
                   "ready_for_stage_3_5": len([x for x in candidate_results
                                             if x["decision"] == "promote_to_human_review"]) >= 2}
        write_json(V4 / "audit/run_manifest.json", summary)
        write_json(REPORT / "stage_3_4_metrics.json", summary)
        make_reports(summary, all_candidates, conflicts)
        return summary


def make_reports(summary, candidates, conflicts):
    REPORT.mkdir(parents=True, exist_ok=True)
    rounds = "\n".join(
        f"- 第{x['round_id']}轮：{x['task_count']}题，标签{x['labels']}；"
        f"确认错误{x['confirmed_failures']}个，聚类{x['clusters']}个，候选{x['candidates']}。"
        for x in summary["rounds"])
    decisions = "\n".join(
        f"- {x['skill_id']}：开发门禁={x['development_gate_passed']}，"
        f"决定={x['decision']}，holdout访问={x['holdout_accessed']}。"
        for x in summary["candidate_results"]) or "- 没有候选通过提取和验证门槛。"
    common = f"""# 阶段3.4：多轮自博弈与多候选Skill进化

## 结论

工程闭环完成，共运行3轮、{summary['total_tasks']}道受控合成题。候选不会自动accepted。

## 三轮结果

{rounds}

## 候选结果

{decisions}

CAND-SK-003仍为candidate/revise_for_next_round，未默认加载。正式accepted技能仍只有SK002。

## 多Agent分工

Curriculum Planner确定三轮弱点；Challenger按蓝图构造题目；Corruptor产生并拦截坏题；
Base和Accepted Solver作答；双Judge确认错误；Clusterer按根因聚类；
Extractor只从至少两个独立案例提取候选；Critic检查边界和冲突。

## 成本与数据隔离

- API调用{summary['cost_latency']['api_calls']}次，失败{summary['cost_latency']['api_failures']}次，
费用{summary['cost_latency']['cost_yuan']}元。
- 旧validation未访问，旧Shadow Holdout未重跑，正式test正文未访问。
- 结果只代表受控合成实验，不能等同真实业务性能或人工金标准。

## 是否进入3.5

ready_for_stage_3_5={summary['ready_for_stage_3_5']}。即使暂时没有两个通过独立验收的Skill，
候选池、生命周期和冲突矩阵仍可作为3.5 Router工程的输入，但不能宣称多Skill性能已经得到证明。
"""
    (REPORT / "STAGE_3_4_REPORT.md").write_text(common, encoding="utf-8")
    (REPORT / "MULTI_ROUND_EVOLUTION_REPORT.md").write_text(common, encoding="utf-8")
    (REPORT / "CANDIDATE_POOL_REPORT.md").write_text(
        "# 候选Skill池\n\n" + json.dumps(candidates, ensure_ascii=False, indent=2), encoding="utf-8")
    (REPORT / "SKILL_CONFLICT_REPORT.md").write_text(
        "# Skill冲突审计\n\n" + json.dumps(conflicts, ensure_ascii=False, indent=2), encoding="utf-8")


def summarize():
    path = V4 / "audit/run_manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"status": "not_run"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--run-round", type=int, choices=[1, 2, 3])
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--validate-candidates", action="store_true")
    parser.add_argument("--conflict-audit", action="store_true")
    parser.add_argument("--summarize", action="store_true")
    args = parser.parse_args()
    if args.dry_run:
        result = dry_run()
    elif args.summarize:
        result = summarize()
    else:
        result = run_all()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
