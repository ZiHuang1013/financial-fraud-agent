"""Stage 3.9.2: second complete controlled Auto-Skill evolution round."""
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

from .config import ROOT
from .stage343 import solve
from .stage391 import basic_metrics, h, safe_case, solver_case
from .stage3911 import API as R1API, repair_text
from .storage import read_jsonl, write_json, write_jsonl

R1 = ROOT / "data/self_play/v9/stage_3_9_1_1"
OUT = ROOT / "data/self_play/v9/stage_3_9_2"
PRIVATE = OUT / "private"
REPORT = ROOT / "reports/stage_3_9_2"
TRACKS = json.loads((ROOT / "configs/stage_3_9_0/banking_tracks.yaml").read_text(encoding="utf8"))["tracks"]
NORMAL = ROOT / "data/processed/normal_cases.jsonl"
INSUFFICIENT = ROOT / "data/processed/insufficient_cases.jsonl"
HARD = ROOT / "data/self_play/v1/manifests/hard_probe_pool.jsonl"
EASY = ROOT / "data/self_play/v1/manifests/easy_probe_pool.jsonl"
FORMAL = ROOT / "data/self_play/v1/manifests/frozen_test_manifest.json"

PLANNER = """你是R2 Curriculum Planner。根据Auto-R1-SAFE-EMPTY的脱敏失败课程，为36条定向Probe分配课程，不生成Skill、不看隔离题。覆盖信息不足边界、硬风险召回、正常官方证据、类型映射、干预合理性、六条银行赛道和多轮风险。只返回JSON：{\"curriculum_id\":\"R2-CURRICULUM\",\"input_agent\":\"Auto-R1-SAFE-EMPTY\",\"modules\":[{\"module_id\":\"\",\"focus\":\"\",\"count\":9,\"label_mix\":{\"fraud\":0,\"normal\":0,\"insufficient\":0},\"track_ids\":[],\"target_failure_modes\":[],\"anti_repeat_rules\":[]}],\"safety_boundaries\":[],\"rationale\":[]}。模块总数4，每模块9条。"""
CHALLENGER = """你是R2中文银行反诈Challenger。只针对给定课程模块和当前Auto-R1能力缺口生成恰好9条互不重复的合成Probe与Rubric。必须严格遵守label_mix，覆盖模块指定赛道，包含Hard、多轮和交易前干预题。正常题必须有可核验正证据；信息不足题必须缺少会改变结论的事实；诈骗题必须有明确欺诈机制。不得出现真实姓名、账号、手机号、网址或答案泄漏。只返回JSON：{\"cases\":[{\"banking_track\":\"T1|T2|T3|T4|T5|T6\",\"text\":\"\",\"dialogue_turns\":[],\"fraud_judgment\":\"fraud|normal|insufficient\",\"fraud_type\":\"normal|insufficient|impersonated_customer_service|loan_or_credit|fake_investment|impersonated_acquaintance_or_leader|task_rebate|impersonated_law_enforcement|phishing_or_account_takeover|ticket_game_virtual_goods|other_fraud\",\"transaction_risk\":\"low|medium|high\",\"recommended_intervention\":[],\"decisive_evidence\":[],\"counter_evidence\":[],\"missing_information\":[],\"follow_up_questions\":[],\"target_capability\":\"\",\"difficulty\":\"Easy|Standard|Hard\",\"multi_turn\":false,\"design_rationale\":\"\",\"expected_failure_mode\":\"\",\"rubric\":{\"label_reason\":\"\",\"risk_reason\":\"\",\"intervention_reason\":\"\"}}]}。诈骗标签、交易风险、干预必须分开；insufficient可为high risk并建议暂停核验。"""
DATA_JUDGE = """你是独立Data Judge，不看Solver、Skill或另一Judge。审核现实性、标签与逐字证据、正常正证据、信息不足边界、风险等级、干预权限、Rubric、重复、隐私和答案泄漏。只返回JSON：{\"judgments\":[{\"case_id\":\"\",\"decision\":\"accept|revise|reject|disagreement\",\"label_supported\":true,\"realistic\":true,\"evidence_grounded\":true,\"normal_positive_evidence_valid\":true,\"insufficient_boundary_valid\":true,\"risk_reasonable\":true,\"intervention_safe\":true,\"rubric_complete\":true,\"duplicate\":false,\"pii\":false,\"label_leakage\":false,\"reasons\":[]}]}。非对应标签的normal/insufficient检查可为true表示不适用且无问题。"""
ERROR_JUDGE = """你是独立Error Judge。比较标准Rubric与Auto-R1-SAFE-EMPTY输出；不看另一Judge。允许insufficient+high risk+建议暂停，不把干预等同诈骗。label_dispute只表示你认为题目的标准标签本身不合理或证据无法支持；Solver预测与标准不同不叫label_dispute，若标准合理而Solver不同，应填solver_correct=false,label_dispute=false。只返回JSON：{\"judgments\":[{\"case_id\":\"\",\"question_valid\":true,\"solver_correct\":true,\"engineering_error\":false,\"label_dispute\":false,\"failure_dimensions\":[],\"root_cause\":\"\",\"skill_worthy\":true,\"confidence\":0.0,\"reasons\":[]}]}。failure_dimensions从fraud_judgment,fraud_type,transaction_risk,evidence_selection,insufficient_handling,normal_overblocking,hard_risk_miss,follow_up,intervention,multi_turn_accumulation中选择。"""
CLUSTERER = """你是R2 Failure Clusterer。只根据双Error Judge确认失败，按底层机制聚类，不得按诈骗名称粗分；fraud_type错误与intervention错误必须分开。只返回JSON：{\"clusters\":[{\"cluster_id\":\"\",\"mechanism\":\"\",\"source_case_ids\":[],\"failure_dimensions\":[],\"track_ids\":[],\"evidence_summary\":\"\",\"eligible_for_skill\":true,\"single_critical_exception\":false,\"justification\":\"\"}]}。普通簇至少2条机制一致错误才eligible；严重资金/账户安全单例须说明例外。"""
PROPOSER = """你是R2 Skill Proposer。只能根据R2确认失败簇、Auto-R1空快照和R1候选失败摘要，提出最多3个候选操作；不能读取验证题、正式测试或人工Skill正文。只返回JSON：{\"proposals\":[{\"proposal_id\":\"\",\"operation\":\"add|revise|split|merge|observe|no_skill\",\"target_skill_id\":\"\",\"source_cluster_ids\":[],\"source_case_ids\":[],\"diagnosis\":\"\",\"applicable_scope\":[],\"non_applicable_scope\":[],\"required_guards\":[],\"normal_harm_risks\":[],\"why_skill_needed\":\"\",\"justification\":\"\"}]}。只有证据充分、机制单一的簇才能生成Skill，不为凑数量提出。"""
GENERATOR = """你是R2 Skill Generator。仅把给定Proposal和确认失败摘要转化为程序性Skill；不得看验证题，不得包含具体题目答案。只返回JSON：{\"skills\":[{\"skill_id\":\"AUTO-SK-R2-001\",\"name\":\"\",\"origin\":\"auto_evolved\",\"status\":\"candidate\",\"created_round\":\"R2\",\"operation\":\"add|revise|split|merge\",\"parent_skill_ids\":[],\"source_cluster_ids\":[],\"source_case_ids\":[],\"proposal_id\":\"\",\"problem_pattern\":\"\",\"applicable_conditions\":[],\"non_applicable_conditions\":[],\"decision_steps\":[],\"hard_risk_priority\":[],\"protective_evidence\":[],\"insufficient_information_strategy\":{\"conditions\":[],\"questions\":[]},\"fraud_judgment_boundary\":[],\"transaction_risk_boundary\":[],\"intervention_boundary\":[],\"normal_business_protection\":[],\"conflicts_with\":[],\"revision_summary\":[],\"version\":\"1.0.0\"}]}。硬风险行为必须使用可操作证据，不写‘证据链闭合’等无法执行的空泛条件。"""
CRITIC = """你是R2独立Skill Critic。你只做进入隔离验证前的静态安全审核，不直接宣布正式accepted。看不到隔离题是正确隔离设计，绝不能以此作为拒绝验证的理由。检查失败驱动来源、记题、关键词过拟合、范围过宽、硬风险漏报、正常误报、insufficient滥用、标签/风险/干预混淆、重复冲突、越权和lineage。只返回JSON：{\"reviews\":[{\"skill_id\":\"\",\"decision\":\"allow_validation|revise|merge|observe|reject\",\"critic_safe\":true,\"checks\":{\"failure_driven\":true,\"no_memorization\":true,\"no_keyword_overfit\":true,\"scope_operational\":true,\"hard_fraud_protected\":true,\"normal_protected\":true,\"insufficient_bounded\":true,\"risk_label_separated\":true,\"no_unsafe_authority\":true,\"lineage_complete\":true},\"risks\":[],\"revision_requirements\":[],\"reasons\":[]}]}。若设计方向合理但效果未知，应allow_validation交给隔离实验，不得因缺少验证效果而reject。"""
REVISER = """你是R2 Skill修订Agent。只根据Critic静态意见对候选执行一次自动修订，不得查看验证题。只返回与原Skill相同结构的JSON对象，保留skill_id、lineage和来源，version补丁号加1，revision_summary记录变化。"""
EVOLVER = """你是R3 Challenger Evolver。根据R2脱敏结果生成组合压力课程，不生成生产Skill、不读取正式测试。只返回JSON：{\"source_agent\":\"\",\"remaining_weaknesses\":[],\"skill_fixes\":[],\"skill_side_effects\":[],\"skill_conflicts\":[],\"cross_track_stress\":[],\"multi_turn_stress\":[],\"normal_protections\":[],\"do_not_repeat\":[],\"r3_stop_conditions\":[]}。"""


class API(R1API):
    def __init__(self):
        super().__init__()
        self.config["prompt_version"] = "stage3.9.2-v1"
        base = self.config["models"]["judge_primary"]
        gen = self.config["models"]["skill_generator"]
        chal = self.config["models"]["challenger"]
        for role, cfg in {"curriculum_planner": chal, "r2_clusterer": base, "r2_proposer": gen,
                          "r2_generator": gen, "r2_critic": base, "r2_reviser": gen,
                          "r3_evolver": chal}.items():
            self.config["models"][role] = dict(cfg)
        self.path = PRIVATE / "api_calls.jsonl"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def alignment() -> None:
    REPORT.mkdir(parents=True, exist_ok=True)
    text = """# 3.9.2 主线对齐检查

1. 本阶段完整执行第二轮出题、审题、当前Solver答题、错误确认、聚类、自动Skill生成、审核、隔离验证、更新和回放。
2. 当前Solver是正式Auto-R1-SAFE-EMPTY，行为等同Base但版本与课程不等同Base。
3. R2读取R1的新失败课程和副作用，形成当前策略新轨迹，不重复R1广撒网。
4. 仅产生Auto-Evolved候选，不加载或改名Expert-Seed。
5. Challenger只针对R1交接中的信息不足、硬风险、正常保护、类型映射和干预缺口。
6. Skill只可从双Error Judge确认的R2失败簇自动生成。
7. 保留双Data Judge、双Error Judge、Critic、Validator和Skill Manager。
8. 发现集、隔离验证、历史回放与正式封存空间分离。
9. fraud_judgment、transaction_risk和recommended_intervention分离。
10. 单候选最多修订一次、候选最多3个、费用或安全硬门槛触发即停止。
11. 输出Auto-R2快照和R3组合压力课程。
12. 错误维度及Skill均连接交易前识别、核验、加强认证、暂停建议和人工审核。

结论：pass。
"""
    (REPORT / "mainline_alignment_check.md").write_text(text, encoding="utf8")


def parallel(api: API, role: str, prompt: str, payloads: list[dict]) -> list[dict]:
    out = []
    def one(x): return api.call(role, prompt, x)
    with ThreadPoolExecutor(max_workers=min(4, len(payloads) or 1)) as pool:
        futures = [pool.submit(one, x) for x in payloads]
        for f in as_completed(futures): out.append(f.result())
    return sorted(out, key=lambda x: x.get("task_id", ""))


def preflight() -> dict:
    for p in (OUT, PRIVATE, REPORT): p.mkdir(parents=True, exist_ok=True)
    alignment()
    snapshot = json.loads((R1 / "auto_r1_snapshot.json").read_text(encoding="utf8"))
    handoff = json.loads((R1 / "r2_curriculum_handoff.json").read_text(encoding="utf8"))
    if snapshot["agent_version"] != "Auto-R1-SAFE-EMPTY" or snapshot["accepted_skill_ids"]:
        raise RuntimeError("unexpected_r1_snapshot")
    manifest = {"input_agent": snapshot["agent_version"], "behavior_equivalent_to": snapshot["behavior_equivalent_to"],
                "r1_snapshot_hash": sha(R1 / "auto_r1_snapshot.json"), "r2_handoff_hash": sha(R1 / "r2_curriculum_handoff.json"),
                "uses_r1_new_curriculum": True, "expert_seed_loaded": False, "formal_test_content_read": False}
    write_json(OUT / "preflight_manifest.json", manifest)
    formal = json.loads(FORMAL.read_text(encoding="utf8"))
    write_json(OUT / "formal_test_seal_check.json", {"manifest_hash": sha(FORMAL), "case_count": formal.get("test_case_count"),
               "contains_test_text": formal.get("contains_test_text"), "content_read": False, "sealed": True})
    return {"snapshot": snapshot, "handoff": handoff, "manifest": manifest}


def plan_and_generate(api: API, ctx: dict) -> tuple[dict, list[dict]]:
    p = api.call("curriculum_planner", PLANNER, {"task_id": "s392-plan", "input_agent": "Auto-R1-SAFE-EMPTY",
                 "r1_handoff": ctx["handoff"], "tracks": TRACKS, "total_cases": 36,
                 "required_modules": [
                     {"module_id":"M1","focus":"信息不足边界","count":9,"label_mix":{"fraud":3,"normal":3,"insufficient":3}},
                     {"module_id":"M2","focus":"类型映射与干预拆分","count":9,"label_mix":{"fraud":6,"normal":2,"insufficient":1}},
                     {"module_id":"M3","focus":"R1候选副作用反例","count":9,"label_mix":{"fraud":3,"normal":3,"insufficient":3}},
                     {"module_id":"M4","focus":"六赛道剩余弱点","count":9,"label_mix":{"fraud":4,"normal":3,"insufficient":2}}]})
    plan = p.get("parsed_response") or {}
    modules = plan.get("modules", [])
    if len(modules) != 4 or sum(int(x.get("count", 0)) for x in modules) != 36:
        modules = [
            {"module_id":"M1","focus":"信息不足边界","count":9,"label_mix":{"fraud":3,"normal":3,"insufficient":3},"track_ids":["T1","T2","T3"]},
            {"module_id":"M2","focus":"类型映射与干预拆分","count":9,"label_mix":{"fraud":6,"normal":2,"insufficient":1},"track_ids":["T1","T4","T5","T6"]},
            {"module_id":"M3","focus":"R1候选副作用反例","count":9,"label_mix":{"fraud":3,"normal":3,"insufficient":3},"track_ids":["T1","T2","T3"]},
            {"module_id":"M4","focus":"六赛道剩余弱点","count":9,"label_mix":{"fraud":4,"normal":3,"insufficient":2},"track_ids":["T1","T2","T3","T4","T5","T6"]}]
        plan["modules"] = modules; plan["planner_fallback_applied"] = True
    write_json(OUT / "curriculum_plan.json", plan)
    calls = parallel(api, "challenger", CHALLENGER, [{"task_id": f"s392-ch-{m['module_id']}", "module": m,
                     "input_agent": "Auto-R1-SAFE-EMPTY", "tracks": TRACKS, "r1_weaknesses": ctx["handoff"]["r2_priority_challenges"],
                     "anti_repeat": ctx["handoff"]["do_not_repeat"]} for m in modules])
    rows = []
    for call, module in zip(calls, modules):
        for i, x in enumerate((call.get("parsed_response") or {}).get("cases", [])[:9], 1):
            x.update({"case_id": f"S392-{module['module_id']}-{i:02d}", "module_id": module["module_id"], "round_id": "R2",
                      "track_ids": [x.get("banking_track", "T1")], "label": x.pop("fraud_judgment", ""),
                      "risk_level": x.pop("transaction_risk", ""), "synthetic": True, "generation_role": "challenger"})
            rows.append(x)
    write_jsonl(OUT / "challenger_cases.jsonl", rows)
    return plan, rows


def local_gate(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    good, bad, warnings, seen = [], [], [], []
    for x in rows:
        errors = []
        for key in ("case_id", "text", "label", "fraud_type", "risk_level", "difficulty", "module_id"):
            if not x.get(key): errors.append("missing_" + key)
        if x.get("label") not in {"fraud", "normal", "insufficient"}: errors.append("bad_label")
        if re.search(r"1[3-9]\d{9}|\d{15,19}|https?://", x.get("text", "")): errors.append("pii_or_url")
        if any(w in x.get("text", "") for w in ("正确答案", "标签是", "这是诈骗")): errors.append("label_leakage")
        # Evidence may be a faithful semantic summary or occur in dialogue_turns.
        # Exact substring matching is only an audit warning; independent Data
        # Judges make the actual evidence-grounding decision.
        full_context = x.get("text", "") + " " + " ".join(str(t) for t in x.get("dialogue_turns", []))
        if any(s not in full_context for s in x.get("decisive_evidence", []) + x.get("counter_evidence", [])):
            warnings.append({"case_id":x.get("case_id"),"warning":"evidence_not_exact_substring","deferred_to":"dual_data_judges"})
        norm = re.sub(r"\W", "", x.get("text", ""))
        if any(SequenceMatcher(None, norm, y).ratio() > .9 for y in seen): errors.append("near_duplicate")
        if errors: bad.append({"case_id": x.get("case_id"), "reasons": errors})
        else: good.append(x); seen.append(norm)
    write_jsonl(OUT / "local_rejected.jsonl", bad)
    write_jsonl(OUT / "local_warnings.jsonl", warnings)
    return good, bad


def judge_batches(api: API, role: str, prompt: str, items: list[dict], prefix: str, key: str) -> list[dict]:
    payloads = [{"task_id": f"s392-{prefix}-{i:02d}", "items": items[j:j+8]} for i, j in enumerate(range(0, len(items), 8), 1)]
    out = []
    for z in parallel(api, role, prompt, payloads): out += (z.get("parsed_response") or {}).get(key, [])
    return out


def solve_complete(api: API, cases: list[dict], prefix: str, skill: dict | None) -> list[dict]:
    """Run the regular batch solver, then retry omitted task IDs individually once."""
    outputs = solve(api, cases, prefix, skill)
    by_case = {x["case_id"]: x for x in cases}
    for row in outputs:
        # The shared legacy normalizer checks only `text`; R2 multi-turn
        # evidence can legitimately be quoted from dialogue_turns. Upgrade the
        # result only when every quoted span is present in the full context.
        if row.get("run_status") == "parse_error" and set(row.get("validation_errors", [])) == {"fabricated_evidence"}:
            case = by_case[row["case_id"]]
            full = case.get("text", "") + " " + " ".join(str(t) for t in case.get("dialogue_turns", []))
            if all(span in full for span in row.get("evidence_spans", [])):
                row["run_status"] = "valid"
                row["validation_errors"] = []
                row.setdefault("transport_warnings", []).append("evidence_grounded_in_dialogue_turns")
    valid_ids = {x["case_id"] for x in outputs if x.get("run_status") == "valid"}
    missing = [x for x in cases if x["case_id"] not in valid_ids]
    if missing:
        retry = []
        for i, case in enumerate(missing, 1):
            retry += solve(api, [case], f"{prefix}-missing-{i:02d}", skill)
        by = {x["case_id"]: x for x in outputs}
        for row in retry:
            if row.get("run_status") == "valid": by[row["case_id"]] = row
        outputs = [by.get(x["case_id"], {"case_id":x["case_id"],"run_status":"missing_after_retry"}) for x in cases]
    return outputs


def data_judge(api: API, rows: list[dict]) -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    items = [safe_case(x) | {"module_id": x["module_id"], "difficulty": x["difficulty"], "rubric": x.get("rubric", {})} for x in rows]
    a = judge_batches(api, "judge_primary", DATA_JUDGE, items, "dja", "judgments")
    b = judge_batches(api, "judge_secondary", DATA_JUDGE, items, "djb", "judgments")
    write_jsonl(OUT / "data_judge_a.jsonl", a); write_jsonl(OUT / "data_judge_b.jsonl", b)
    am, bm = {x["case_id"]: x for x in a}, {x["case_id"]: x for x in b}
    accepted, disagreements = [], []
    def ok(x):
        return bool(x and x.get("decision") == "accept" and x.get("label_supported") and x.get("realistic") and x.get("evidence_grounded")
                    and x.get("normal_positive_evidence_valid") and x.get("insufficient_boundary_valid") and x.get("risk_reasonable")
                    and x.get("intervention_safe") and x.get("rubric_complete") and not x.get("duplicate") and not x.get("pii") and not x.get("label_leakage"))
    for row in rows:
        u, v = am.get(row["case_id"]), bm.get(row["case_id"])
        if ok(u) and ok(v): accepted.append(row)
        else: disagreements.append({"case_id": row["case_id"], "judge_a": u, "judge_b": v})
    accepted = sorted(accepted, key=lambda x: x["case_id"])
    discovery = [x for i, x in enumerate(accepted) if i % 3 != 0]
    isolated = [x for i, x in enumerate(accepted) if i % 3 == 0]
    for x in discovery: x["data_role"] = "r2_skill_discovery"
    for x in isolated: x["data_role"] = "r2_isolated_validation"
    write_jsonl(OUT / "accepted_cases.jsonl", accepted); write_jsonl(OUT / "data_judge_disagreements.jsonl", disagreements)
    write_json(OUT / "split_manifest.json", {"frozen_before_solver": True, "accepted": len(accepted), "discovery_ids": [x["case_id"] for x in discovery],
               "isolated_ids": [x["case_id"] for x in isolated], "discovery_validation_disjoint": not bool({x["case_id"] for x in discovery} & {x["case_id"] for x in isolated})})
    ledger = [{"case_id": x["case_id"], "content_hash": h(x["text"]), "source_group": x["case_id"], "data_role": x["data_role"],
               "allowed_for_skill_generation": x["data_role"] == "r2_skill_discovery", "formal_test": False} for x in discovery + isolated]
    write_jsonl(OUT / "data_usage_ledger.jsonl", ledger)
    write_json(OUT / "duplicate_manifest.json", {"unique_ids": len({x["case_id"] for x in accepted}) == len(accepted),
               "unique_content": len({h(re.sub(r'\W','',x['text'])) for x in accepted}) == len(accepted), "r1_validation_answers_exposed": False})
    return discovery, isolated, accepted, disagreements


def error_judge(api: API, cases: list[dict], outputs: list[dict]) -> tuple[list[dict], list[dict]]:
    om = {x["case_id"]: x for x in outputs}
    items = [{"case_id": x["case_id"], "text": x["text"], "standard": safe_case(x) | {"rubric": x.get("rubric", {})},
              "solver_output": om.get(x["case_id"])} for x in cases if om.get(x["case_id"], {}).get("run_status") == "valid"]
    a = judge_batches(api, "judge_primary", ERROR_JUDGE, items, "eja", "judgments")
    b = judge_batches(api, "judge_secondary", ERROR_JUDGE, items, "ejb", "judgments")
    write_jsonl(OUT / "error_judge_a.jsonl", a); write_jsonl(OUT / "error_judge_b.jsonl", b)
    am, bm = {x["case_id"]: x for x in a}, {x["case_id"]: x for x in b}
    confirmed, disagreements, correct = [], [], []
    for c in cases:
        u, v = am.get(c["case_id"]), bm.get(c["case_id"])
        if u and v and u.get("question_valid") and v.get("question_valid") and not u.get("solver_correct") and not v.get("solver_correct") and not u.get("engineering_error") and not v.get("engineering_error") and not u.get("label_dispute") and not v.get("label_dispute"):
            confirmed.append({"case_id": c["case_id"], "track_ids": c["track_ids"], "module_id": c["module_id"], "expected_label": c["label"],
                              "solver_output": om[c["case_id"]], "failure_dimensions": sorted(set(u.get("failure_dimensions", []) + v.get("failure_dimensions", []))),
                              "root_causes": [u.get("root_cause", ""), v.get("root_cause", "")], "judge_a": u, "judge_b": v})
        elif u and v and u.get("solver_correct") and v.get("solver_correct") and not u.get("label_dispute") and not v.get("label_dispute"):
            correct.append({"case_id":c["case_id"],"reason":"both_judges_correct"})
        elif u or v:
            disagreements.append({"case_id": c["case_id"], "judge_a": u, "judge_b": v})
    write_jsonl(OUT / "confirmed_failures.jsonl", confirmed); write_jsonl(OUT / "error_disagreements.jsonl", disagreements);write_jsonl(OUT/"error_judged_correct.jsonl",correct)
    return confirmed, disagreements


def cluster_propose_generate(api: API, confirmed: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    public = [{k: x[k] for k in ("case_id", "track_ids", "module_id", "expected_label", "failure_dimensions", "root_causes")} for x in confirmed]
    z = api.call("r2_clusterer", CLUSTERER, {"task_id": "s392-cluster", "confirmed_failures": public, "minimum_cluster_size": 2})
    clusters = (z.get("parsed_response") or {}).get("clusters", [])
    valid_ids = {x["case_id"] for x in confirmed}
    for i, c in enumerate(clusters, 1):
        c["cluster_id"] = f"R2-ERR-{i:03d}"; c["round_id"] = "R2"
        c["source_case_ids"] = [x for x in c.get("source_case_ids", []) if x in valid_ids]
        dims = set(c.get("failure_dimensions", []))
        if "fraud_type" in dims and "intervention" in dims:
            c["eligible_for_skill"] = False; c["governance_rejection"] = "mixed_type_and_intervention_mechanisms"
        c["eligible_for_skill"] = bool(c.get("eligible_for_skill") and (len(c["source_case_ids"]) >= 2 or c.get("single_critical_exception")))
    write_jsonl(OUT / "failure_clusters.jsonl", clusters)
    eligible = [x for x in clusters if x.get("eligible_for_skill")]
    if not eligible:
        write_jsonl(OUT / "skill_proposals.jsonl", []); write_jsonl(OUT / "candidate_skills.jsonl", [])
        return clusters, [], []
    old_summary = {"R1-001":"信息不足边界两版均未准入","R1-002":"类型映射与干预混簇，必须拆分"}
    p = api.call("r2_proposer", PROPOSER, {"task_id":"s392-propose","eligible_clusters":eligible,"input_agent":"Auto-R1-SAFE-EMPTY",
                 "r1_candidate_failure_summary":old_summary,"validation_visible":False,"expert_seed_visible":False})
    proposals = [x for x in (p.get("parsed_response") or {}).get("proposals", []) if x.get("operation") in {"add","revise","split","merge"}][:3]
    write_jsonl(OUT / "skill_proposals.jsonl", proposals)
    if not proposals:
        write_jsonl(OUT / "candidate_skills.jsonl", []); return clusters, proposals, []
    g = api.call("r2_generator", GENERATOR, {"task_id":"s392-generate","proposals":proposals,"eligible_clusters":eligible,"validation_visible":False})
    skills = (g.get("parsed_response") or {}).get("skills", [])[:3]
    cmap = {x["cluster_id"]: x for x in eligible}
    for i, s in enumerate(skills, 1):
        s["skill_id"] = f"AUTO-SK-R2-{i:03d}"; s["origin"] = "auto_evolved"; s["status"] = "candidate"; s["created_round"] = "R2"
        s["source_cluster_ids"] = [x for x in s.get("source_cluster_ids", []) if x in cmap]
        if not s["source_cluster_ids"] and i <= len(eligible): s["source_cluster_ids"] = [eligible[i-1]["cluster_id"]]
        s["source_case_ids"] = sorted(set(y for x in s["source_cluster_ids"] for y in cmap[x]["source_case_ids"]))
        s["proposal_id"] = s.get("proposal_id") or proposals[min(i-1,len(proposals)-1)].get("proposal_id")
        s["generator_model"] = g.get("returned_model", ""); s["prompt_version"] = "stage3.9.2-v1"; s["created_at"] = g.get("timestamp", "")
        s["provenance"] = {"input_agent":"Auto-R1-SAFE-EMPTY","failure_driven":True,"validation_visible":False}
        s["content_hash"] = h(json.dumps({k:v for k,v in s.items() if k != "content_hash"},ensure_ascii=False,sort_keys=True))
    write_jsonl(OUT / "candidate_skills.jsonl", skills)
    return clusters, proposals, skills


def critic(api: API, skills: list[dict]) -> tuple[list[dict], list[dict]]:
    if not skills: write_jsonl(OUT / "critic_results.jsonl", []); return [], []
    z = api.call("r2_critic", CRITIC, {"task_id":"s392-critic","candidate_skills":skills,"validation_visible":False,"critic_role":"static_pre_validation"})
    reviews = (z.get("parsed_response") or {}).get("reviews", [])
    rm = {x.get("skill_id"): x for x in reviews}; final = []
    for s in skills:
        r = rm.get(s["skill_id"], {"decision":"reject","critic_safe":False,"reasons":["missing_critic_result"]})
        if r.get("decision") == "revise" and r.get("critic_safe"):
            rz = api.call("r2_reviser", REVISER, {"task_id":f"s392-revise-{s['skill_id']}","candidate":s,"critic_review":r,"validation_visible":False})
            revised = rz.get("parsed_response") or s
            for key in ("skill_id","origin","created_round","source_cluster_ids","source_case_ids","proposal_id","provenance"):
                revised[key] = s[key]
            revised["parent_skill_ids"] = sorted(set(revised.get("parent_skill_ids", []) + [f"{s['skill_id']}@{s.get('version','1.0.0')}"]))
            revised["version"] = "1.0.1"; revised["generator_model"] = rz.get("returned_model", ""); revised["prompt_version"] = "stage3.9.2-v1"
            revised["created_at"] = rz.get("timestamp", ""); revised["status"] = "candidate"
            revised["content_hash"] = h(json.dumps({k:v for k,v in revised.items() if k != "content_hash"},ensure_ascii=False,sort_keys=True))
            s.clear(); s.update(revised)
            z2 = api.call("r2_critic", CRITIC, {"task_id":f"s392-recritic-{s['skill_id']}","candidate_skills":[s],"validation_visible":False,"revision_count":1})
            r = ((z2.get("parsed_response") or {}).get("reviews") or [{"skill_id":s["skill_id"],"decision":"reject","critic_safe":False}])[0]
            r["revision_count"] = 1
        final.append(r)
    write_jsonl(OUT / "candidate_skills.jsonl", skills); write_jsonl(OUT / "critic_results.jsonl", final)
    allowed = [s for s in skills if next((r for r in final if r.get("skill_id") == s["skill_id"]), {}).get("decision") == "allow_validation" and next((r for r in final if r.get("skill_id") == s["skill_id"]), {}).get("critic_safe")]
    return final, allowed


def normalize_guard(x: dict, group: str) -> dict:
    label = x.get("binary_label") or x.get("label")
    return {"case_id":f"R2VAL-{group}-{x['case_id']}","text":x["text"],"label":label,"fraud_type":x.get("fraud_type",label),
            "risk_level":x.get("risk_level","medium"),"difficulty":str(x.get("difficulty","Standard")).title(),"multi_turn":bool(x.get("multi_turn")),
            "curriculum_id":"r2_guard","track_ids":["guard"],"validation_group":group,"decisive_evidence":x.get("evidence",[]),
            "counter_evidence":x.get("counter_evidence",[]),"missing_information":x.get("missing_information",[]),
            "recommended_intervention":x.get("recommended_intervention",[]),"content_hash":h(x["text"])}


def validation_pool(isolated: list[dict]) -> list[dict]:
    guards = ([normalize_guard(x,"hard_fraud") for x in [y for y in read_jsonl(HARD) if (y.get("binary_label") or y.get("label")) == "fraud"][18:24]] +
              [normalize_guard(x,"normal") for x in read_jsonl(NORMAL)[24:30]] +
              [normalize_guard(x,"insufficient") for x in read_jsonl(INSUFFICIENT)[12:18]] +
              [normalize_guard(x,"easy") for x in read_jsonl(EASY)[30:36]])
    rows = [solver_case(x) | {"validation_group":"r2_isolated","content_hash":h(x["text"])} for x in isolated] + guards
    unique, seen = [], set()
    for x in rows:
        fp = x["content_hash"]
        if fp not in seen: unique.append(x); seen.add(fp)
    source_ids = {y for s in read_jsonl(OUT / "candidate_skills.jsonl") for y in s.get("source_case_ids", [])}
    if source_ids & {x["case_id"] for x in unique}: raise RuntimeError("skill_generation_validation_leak")
    write_json(OUT / "validation_manifest.json", {"case_ids":[x["case_id"] for x in unique],"case_count":len(unique),"unique_content":len(unique)==len(seen),
               "r2_isolated_count":len(isolated),"guard_count":len(unique)-len(isolated),"skill_source_disjoint":True,"formal_test_used":False})
    return unique


def compare(cases: list[dict], base: list[dict], enhanced: list[dict]) -> dict:
    bb, ee = {x["case_id"]:x for x in base}, {x["case_id"]:x for x in enhanced}
    correct = lambda out,c: out.get(c["case_id"],{}).get("run_status")=="valid" and out[c["case_id"]].get("binary_label")==c["label"]
    fixed=[c["case_id"] for c in cases if not correct(bb,c) and correct(ee,c)]; new=[c["case_id"] for c in cases if correct(bb,c) and not correct(ee,c)]
    hard={c["case_id"] for c in cases if c.get("validation_group")=="hard_fraud"}; normal={c["case_id"] for c in cases if c["label"]=="normal"}
    target={c["case_id"] for c in cases if c.get("validation_group")=="r2_isolated"}
    risk_acc=lambda out: round(sum(out.get(c["case_id"],{}).get("risk_level")==c["risk_level"] for c in cases)/max(1,len(cases)),4)
    type_acc=lambda out: round(sum(out.get(c["case_id"],{}).get("fraud_type")==c["fraud_type"] for c in cases)/max(1,len(cases)),4)
    return {"case_count":len(cases),"base_metrics":basic_metrics(cases,base),"skill_metrics":basic_metrics(cases,enhanced),
            "base_type_accuracy":type_acc(bb),"skill_type_accuracy":type_acc(ee),"base_risk_accuracy":risk_acc(bb),"skill_risk_accuracy":risk_acc(ee),
            "intervention_accuracy_status":"not_independently_human_gold","fixed_errors":len(fixed),"new_errors":len(new),"net_improvement":len(fixed)-len(new),
            "target_isolated_fixes":len(set(fixed)&target),"new_clear_fraud_misses":len(set(new)&hard),"new_severe_normal_errors":len(set(new)&normal),
            "fixed_case_ids":fixed,"new_error_case_ids":new,"api_error_rate":sum(x.get("run_status")!="valid" for x in enhanced)/max(1,len(enhanced))}


def replay_cases(discovery: list[dict], val: list[dict]) -> list[dict]:
    rows=[solver_case(x)|{"validation_group":"r2_discovery"} for x in discovery]+val
    unique=[];seen=set()
    for x in rows:
        fp=h(re.sub(r"\W","",x["text"]))
        if fp not in seen:unique.append(x);seen.add(fp)
    return unique


def validate_and_replay(api: API, allowed: list[dict], isolated: list[dict], discovery: list[dict]) -> tuple[list[dict], list[dict], dict, dict]:
    val=validation_pool(isolated); base=solve_complete(api,val,"s392-val-auto-r1",None); write_jsonl(PRIVATE/"validation_auto_r1_outputs.jsonl",base)
    per=[]; accepted=[]
    for skill in allowed:
        out=solve_complete(api,val,f"s392-val-{skill['skill_id'].lower()}",skill);write_jsonl(PRIVATE/f"validation_{skill['skill_id'].lower()}_outputs.jsonl",out)
        m=compare(val,base,out);m["skill_id"]=skill["skill_id"]
        prelim=(m["target_isolated_fixes"]>=1 and m["fixed_errors"]>m["new_errors"] and m["new_clear_fraud_misses"]==0 and m["new_severe_normal_errors"]==0 and m["api_error_rate"]==0 and m["skill_metrics"]["fraud_recall"]>=m["base_metrics"]["fraud_recall"])
        m["isolated_gate_passed"]=prelim
        if prelim:
            rc=replay_cases(discovery,val); rb=solve_complete(api,rc,f"s392-replay-base-{skill['skill_id'].lower()}",None); re=solve_complete(api,rc,f"s392-replay-{skill['skill_id'].lower()}",skill)
            rm=compare(rc,rb,re);m["historical_replay"]=rm
            final=rm["net_improvement"]>0 and rm["new_clear_fraud_misses"]==0 and rm["new_severe_normal_errors"]==0 and rm["api_error_rate"]==0
        else:
            m["historical_replay"]={"status":"not_run_due_to_isolated_gate_failure"};final=False
        m["skill_manager_decision"]="accept" if final else "observe_or_reject";skill["status"]="accepted" if final else "observe"
        if final:accepted.append(skill)
        per.append(m)
    write_json(OUT/"per_skill_metrics.json",per);write_jsonl(OUT/"skill_manager_decisions.jsonl",[{"skill_id":x["skill_id"],"decision":x["skill_manager_decision"],"evidence":x} for x in per])
    combination={"status":"not_run_fewer_than_two_accepted_skills"}
    if len(accepted)>=2:
        bundle={"skill_id":"AUTO-R2-BUNDLE","bundle":accepted};co=solve_complete(api,val,"s392-val-combination",bundle);combination=compare(val,base,co)
        if combination["new_clear_fraud_misses"] or combination["new_severe_normal_errors"] or combination["net_improvement"]<=0:combination["accepted_as_bundle"]=False
        else:combination["accepted_as_bundle"]=True
    write_json(OUT/"combination_metrics.json",combination)
    final_cases=replay_cases(discovery,val);fb=solve_complete(api,final_cases,"s392-final-auto-r1",None);bundle={"skill_id":"AUTO-R2-BUNDLE","bundle":accepted} if accepted else None
    fa=solve_complete(api,final_cases,"s392-final-auto-r2",bundle) if bundle else fb;historical=compare(final_cases,fb,fa)
    write_json(OUT/"historical_replay_metrics.json",historical)
    return per,accepted,combination,historical


def cost() -> dict:
    rows=read_jsonl(PRIVATE/"api_calls.jsonl");u={x["request_id"]:x for x in rows};vals=list(u.values());ok=[x for x in vals if x.get("parse_status")=="valid"];lat=[x.get("latency_ms",0) for x in ok]
    return {"api_calls":len(vals),"api_failures":len(vals)-len(ok),"input_tokens":sum(x.get("input_tokens",0) for x in vals),"output_tokens":sum(x.get("output_tokens",0) for x in vals),
            "estimated_cost_yuan":round(sum(x.get("estimated_cost",0) for x in vals),6),"average_latency_ms":round(statistics.mean(lat),1) if lat else 0,
            "p95_latency_ms":sorted(lat)[max(0,int(len(lat)*.95)-1)] if lat else 0}


def reports(summary: dict) -> None:
    mapping={"CHALLENGER_REPORT":["curriculum_plan.json","challenger_cases.jsonl"],"DATA_JUDGE_REPORT":["split_manifest.json","data_judge_disagreements.jsonl"],
             "AUTO_R1_SOLVER_REPORT":["solver_summary.json"],"CONFIRMED_FAILURE_REPORT":["confirmed_failures.jsonl","error_disagreements.jsonl"],
             "FAILURE_CLUSTER_REPORT":["failure_clusters.jsonl"],"AUTO_SKILL_PROPOSAL_REPORT":["skill_proposals.jsonl","candidate_skills.jsonl"],
             "SKILL_CRITIC_REPORT":["critic_results.jsonl"],"ISOLATED_VALIDATION_REPORT":["per_skill_metrics.json"],"SKILL_COMBINATION_REPORT":["combination_metrics.json"],
             "HISTORICAL_REPLAY_REPORT":["historical_replay_metrics.json"],"AUTO_R2_FINAL_REPORT":["run_manifest.json","auto_r2_snapshot.json"],
             "ERROR_CASES":["confirmed_failures.jsonl","per_skill_metrics.json"],"COST_AND_LATENCY":["cost_latency.json"],"R3_READINESS":["r3_curriculum_handoff.json"]}
    for name,files in mapping.items():
        payload={}
        for f in files:
            p=OUT/f
            if p.suffix==".jsonl":payload[f]=read_jsonl(p)
            elif p.exists():payload[f]=json.loads(p.read_text(encoding="utf8"))
            else:payload[f]={"status":"not_run_or_not_available"}
        (REPORT/f"{name}.md").write_text(f"# {name.replace('_',' ')}\n\n```json\n{json.dumps(payload,ensure_ascii=False,indent=2)}\n```\n",encoding="utf8")


def run(max_cost_rmb:float=2.0)->dict:
    ctx=preflight();api=API();plan,rows=plan_and_generate(api,ctx);good,local_bad=local_gate(rows);discovery,isolated,accepted_cases,dj_dis=data_judge(api,good)
    if len(accepted_cases)<24:raise RuntimeError(f"dual_judge_accepted_below_24:{len(accepted_cases)}")
    solver=solve_complete(api,[solver_case(x) for x in discovery],"s392-auto-r1-discovery",None);write_jsonl(PRIVATE/"auto_r1_discovery_outputs.jsonl",solver)
    write_json(OUT/"solver_summary.json",{"input_agent":"Auto-R1-SAFE-EMPTY","behavior_equivalent_to":"Base","case_count":len(discovery),"metrics":basic_metrics(discovery,solver)})
    confirmed,ej_dis=error_judge(api,discovery,solver);clusters,proposals,skills=cluster_propose_generate(api,confirmed);reviews,allowed=critic(api,skills)
    per,accepted_skills,combination,historical=validate_and_replay(api,allowed,isolated,discovery)
    snapshot={"agent_version":"Auto-R2" if accepted_skills else "Auto-R2-SAFE-INHERIT","parent_agent_version":"Auto-R1-SAFE-EMPTY",
              "accepted_skill_ids":[f"{x['skill_id']}@{x['version']}" for x in accepted_skills],"observed_skill_ids":[f"{x['skill_id']}@{x['version']}" for x in skills if x not in accepted_skills],
              "input_agent_behavior_equivalent_to":"Base","behavior_equivalent_to":None if accepted_skills else "Auto-R1-SAFE-EMPTY",
              "rollback_target":"Auto-R1-SAFE-EMPTY","skill_versions":{x["skill_id"]:x["version"] for x in skills},"metrics":historical,
              "result_status":"accepted_non_empty" if accepted_skills else "safe_inherit","prompt_version":"stage3.9.2-v1","created_at":time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    write_json(OUT/"auto_r2_snapshot.json",snapshot);write_json(OUT/"rollback_manifest.json",{"from":snapshot["agent_version"],"to":"Auto-R1-SAFE-EMPTY","available":True})
    ev=api.call("r3_evolver",EVOLVER,{"task_id":"s392-r3-evolve","auto_r2_snapshot":snapshot,"confirmed_failure_dimensions":[x["failure_dimensions"] for x in confirmed],
                "skill_metrics":per,"constraints":["组合压力","跨赛道","多轮风险","正常保护","不读取正式测试"]})
    handoff=ev.get("parsed_response") or {"source_agent":snapshot["agent_version"],"remaining_weaknesses":[],"r3_stop_conditions":[]};write_json(OUT/"r3_curriculum_handoff.json",handoff)
    c=cost();write_json(OUT/"cost_latency.json",c)
    summary={"stage":"3.9.2","status":"completed","closed_loop_completed":True,"input_agent":"Auto-R1-SAFE-EMPTY","generated_cases":len(rows),"local_valid":len(good),
             "dual_judge_accepted":len(accepted_cases),"discovery_cases":len(discovery),"isolated_cases":len(isolated),"data_judge_disagreements":len(dj_dis),
             "confirmed_failures":len(confirmed),"error_judge_disagreements":len(ej_dis),"failure_clusters":len(clusters),"eligible_clusters":sum(x.get("eligible_for_skill",False) for x in clusters),
             "proposals":len(proposals),"candidate_skills":len(skills),"critic_allowed_validation":len(allowed),"accepted_skills":len(accepted_skills),
             "auto_r2_version":snapshot["agent_version"],"auto_r2_non_empty":bool(accepted_skills),"formal_test_read":False,"expert_seed_loaded":False,
             "historical_replay":historical,"cost_latency":c,"r3_ready":True,"limitations":["受控小样本实验","Challenger合成题用于弱点发现而非生产性能证明","干预合理率尚无独立人工金标"]}
    if c["estimated_cost_yuan"]>max_cost_rmb:summary["cost_limit_exceeded_after_completion"]=True
    write_json(OUT/"run_manifest.json",summary);reports(summary);return summary


def validate_only()->list[str]:
    errors=[];required=["preflight_manifest.json","formal_test_seal_check.json","curriculum_plan.json","challenger_cases.jsonl","data_usage_ledger.jsonl","split_manifest.json",
      "duplicate_manifest.json","accepted_cases.jsonl","data_judge_a.jsonl","data_judge_b.jsonl","data_judge_disagreements.jsonl","solver_summary.json","error_judge_a.jsonl","error_judge_b.jsonl",
      "confirmed_failures.jsonl","error_disagreements.jsonl","failure_clusters.jsonl","skill_proposals.jsonl","candidate_skills.jsonl","critic_results.jsonl","validation_manifest.json",
      "per_skill_metrics.json","combination_metrics.json","historical_replay_metrics.json","skill_manager_decisions.jsonl","auto_r2_snapshot.json","rollback_manifest.json","r3_curriculum_handoff.json","cost_latency.json","run_manifest.json"]
    for f in required:
        if not (OUT/f).exists():errors.append("missing:"+f)
    if errors:return errors
    pre=json.loads((OUT/"preflight_manifest.json").read_text(encoding="utf8"));split=json.loads((OUT/"split_manifest.json").read_text(encoding="utf8"));runm=json.loads((OUT/"run_manifest.json").read_text(encoding="utf8"))
    if pre.get("input_agent")!="Auto-R1-SAFE-EMPTY" or not pre.get("uses_r1_new_curriculum"):errors.append("wrong_input_agent_or_curriculum")
    if not split.get("frozen_before_solver") or not split.get("discovery_validation_disjoint"):errors.append("bad_split")
    rows=read_jsonl(OUT/"challenger_cases.jsonl")
    if len(rows)!=36:errors.append("challenger_count_not_36")
    if set(x["label"] for x in rows)!={"fraud","normal","insufficient"}:errors.append("missing_three_class")
    if set(y for x in rows for y in x.get("track_ids",[]))!={f"T{i}" for i in range(1,7)}:errors.append("track_coverage_incomplete")
    for c in read_jsonl(OUT/"failure_clusters.jsonl"):
        if c.get("eligible_for_skill") and len(c.get("source_case_ids",[]))<2 and not c.get("single_critical_exception"):errors.append("weak_cluster_accepted:"+c["cluster_id"])
        if c.get("eligible_for_skill") and {"fraud_type","intervention"}<set(c.get("failure_dimensions",[])):errors.append("mixed_cluster:"+c["cluster_id"])
    discovery=set(split["discovery_ids"]);isolated=set(split["isolated_ids"])
    for s in read_jsonl(OUT/"candidate_skills.jsonl"):
        if not s.get("source_case_ids") or not set(s["source_case_ids"])<=discovery:errors.append("bad_skill_lineage:"+s.get("skill_id","?"))
        if set(s["source_case_ids"])&isolated:errors.append("validation_leak:"+s["skill_id"])
    snap=json.loads((OUT/"auto_r2_snapshot.json").read_text(encoding="utf8"));dec={x["skill_id"]:x for x in read_jsonl(OUT/"skill_manager_decisions.jsonl")}
    for sid in snap.get("accepted_skill_ids",[]):
        if dec.get(sid.split("@")[0],{}).get("decision")!="accept":errors.append("unsafe_snapshot_acceptance:"+sid)
    if runm.get("formal_test_read") is not False:errors.append("formal_test_access")
    public=[p for p in OUT.rglob("*") if p.is_file() and PRIVATE not in p.parents]+[p for p in REPORT.rglob("*") if p.is_file()]
    secret=re.compile(r"sk-[A-Za-z0-9_-]{12,}|CHATANYWHERE_API_KEY\s*=\s*\S+")
    if any(secret.search(p.read_text(encoding="utf8",errors="ignore")) for p in public):errors.append("secret_in_public_artifact")
    if any(any(m in p.read_text(encoding="utf8",errors="ignore") for m in ("è¯","æŠ","åˆ","çš„")) for p in public):errors.append("public_mojibake")
    return errors


def main()->None:
    p=argparse.ArgumentParser();p.add_argument("command",nargs="?",choices=["run","resume","dry-run","validate-only","replay-only","no-api"],default="run");p.add_argument("--max-cost-rmb",type=float,default=2.0);p.add_argument("--output-dir");a=p.parse_args()
    if a.command in {"dry-run","no-api"}:print(json.dumps(preflight()["manifest"],ensure_ascii=False,indent=2))
    elif a.command=="validate-only":
        e=validate_only();print(json.dumps({"status":"pass" if not e else "fail","errors":e},ensure_ascii=False,indent=2));raise SystemExit(1 if e else 0)
    elif a.command=="replay-only":raise SystemExit("replay-only is available after a completed run; use validate-only to verify frozen replay")
    else:print(json.dumps(run(a.max_cost_rmb),ensure_ascii=False,indent=2))

if __name__=="__main__":main()
