from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

from src.detector import FraudDetector, LLMFraudDetector


PRICE_PER_1K = {
    "deepseek-v3.2": (0.0012, 0.0018),
    "deepseek-chat": (0.0012, 0.0018),
    "deepseek-reasoner": (0.0024, 0.0096),
}

SKILL_TEMPLATES = {
    "冒充客服诈骗": "当退款、理赔、取消业务与会议软件、投屏、远程控制、验证码或转账要求组合出现时，应显著提高风险；个人信息准确不等于身份可信。",
    "虚假投资理财诈骗": "将异常收益承诺、群聊导师或情感关系，与陌生平台、限时入金、提现受阻或追加税费组合判断；账面盈利和前期小额提现不能证明平台真实。",
    "刷单返利诈骗": "兼职任务若经历小额返利后要求垫付、联单、补单或以操作错误冻结本金，应识别为典型沉没成本诱导。",
    "冒充熟人或领导诈骗": "新账号或新号码以领导、老师、亲友身份要求紧急付款，同时阻止电话或当面核验，应优先核验身份与收款主体。",
    "公检法诈骗": "公检法不会通过网络发送逮捕令、要求保密隔离、持续通话、屏幕共享或向所谓安全监管账户转账。",
    "贷款或征信诈骗": "以贷款放款、注销校园贷或修复征信为由要求先付保证金、解冻费、刷流水或验证码，属于高危先付费模式。",
    "钓鱼或账户盗用": "短链接、仿冒登录页、重新认证和索取验证码密码属于账户接管风险；验证码不能转告任何人。",
    "票务或游戏交易诈骗": "要求脱离正规平台、私下转账，并在付款后追加保证金、认证费或解冻费，是高危交易链条。",
    "正常交易": "不能只因出现高金额或风险关键词就报警；官方渠道、本人账户、当面核验、否定风险操作和安全宣传语境是重要降风险证据。",
}


@dataclass
class RunRecord:
    case_id: str
    repeat: int
    expected_level: str
    expected_type: str
    predicted_level: str
    predicted_type: str
    score: int
    engine: str
    model: str
    usage: dict
    latency_seconds: float
    estimated_cost_yuan: float
    hit_signals: list[str]
    risk_reason: str
    correct_level: bool
    correct_type: bool
    error: str = ""


def load_cases(path: str | Path = "data/v1_cases.jsonl") -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def estimate_cost(model: str, usage: dict) -> float:
    input_price, output_price = PRICE_PER_1K.get(model, (0.0, 0.0))
    prompt = usage.get("prompt_tokens", usage.get("input_tokens", 0)) or 0
    completion = usage.get("completion_tokens", usage.get("output_tokens", 0)) or 0
    return round(prompt / 1000 * input_price + completion / 1000 * output_price, 6)


def is_fraud(level: str) -> bool:
    return level in {"中风险", "高风险"}


def metrics(records: Iterable[RunRecord]) -> dict:
    rows = [r for r in records if not r.error]
    if not rows:
        return {"count": 0, "error_count": 0}
    tp = sum(is_fraud(r.expected_level) and is_fraud(r.predicted_level) for r in rows)
    tn = sum(not is_fraud(r.expected_level) and not is_fraud(r.predicted_level) for r in rows)
    fp = sum(not is_fraud(r.expected_level) and is_fraud(r.predicted_level) for r in rows)
    fn = sum(is_fraud(r.expected_level) and not is_fraud(r.predicted_level) for r in rows)
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    fraud_rows = [r for r in rows if is_fraud(r.expected_level)]
    type_rows = [r for r in fraud_rows if r.correct_level]
    return {
        "count": len(rows), "error_count": sum(bool(r.error) for r in records),
        "level_accuracy": round(sum(r.correct_level for r in rows) / len(rows), 4),
        "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4),
        "false_positive_rate": round(fp / (fp + tn), 4) if fp + tn else 0,
        "high_risk_recall": round(sum(r.predicted_level == "高风险" for r in fraud_rows) / len(fraud_rows), 4) if fraud_rows else 0,
        "type_accuracy_on_detected_fraud": round(sum(r.correct_type for r in type_rows) / len(type_rows), 4) if type_rows else 0,
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "total_tokens": sum((r.usage.get("total_tokens", 0) or 0) for r in rows),
        "estimated_cost_yuan": round(sum(r.estimated_cost_yuan for r in rows), 4),
        "average_latency_seconds": round(sum(r.latency_seconds for r in rows) / len(rows), 3),
    }


def format_skills(skills: list[dict]) -> str:
    active = [s for s in skills if s.get("status") in {"candidate", "verified"}]
    if not active:
        return ""
    lines = ["以下是从历史失败案例提炼的候选反诈技能。它们是辅助证据，必须结合当前输入事实使用："]
    lines.extend(f"- [{s['skill_id']}] {s['name']}：{s['instruction']}" for s in active)
    return "\n".join(lines)


class SkillEnhancedDetector:
    def __init__(self, detector: LLMFraudDetector, skills: list[dict]):
        self.detector, self.skill_text = detector, format_skills(skills)

    def analyze(self, text: str, amount: float):
        original = self.detector.prompt
        if self.skill_text:
            self.detector.prompt = original + "\n\n" + self.skill_text
        try:
            return self.detector.analyze(text, amount)
        finally:
            self.detector.prompt = original


def run_cases(cases: list[dict], detector, repeats: int, label: str) -> list[RunRecord]:
    records = []
    for case in cases:
        for repeat in range(1, repeats + 1):
            started = time.perf_counter()
            try:
                result = detector.analyze(case["text"], case.get("amount", 0))
                latency = time.perf_counter() - started
                record = RunRecord(case["id"], repeat, case["label"], case["type"],
                    result.risk_level, result.fraud_type, result.risk_score, label,
                    result.model, result.usage, round(latency, 3), estimate_cost(result.model, result.usage),
                    result.hit_signals, result.risk_reason,
                    result.risk_level == case["label"], result.fraud_type == case["type"])
            except Exception as exc:
                latency = time.perf_counter() - started
                record = RunRecord(case["id"], repeat, case["label"], case["type"],
                    "ERROR", "ERROR", 0, label, "", {}, round(latency, 3), 0, [], "", False, False, str(exc))
            records.append(record)
            print(f"[{label}] {case['id']} {repeat}/{repeats}: {record.predicted_level} ({record.latency_seconds}s)")
    return records


def classify_failures(cases: list[dict], records: list[RunRecord]) -> list[dict]:
    case_map = {c["id"]: c for c in cases}
    grouped = defaultdict(list)
    for record in records:
        grouped[record.case_id].append(record)
    failures = []
    for case_id, rows in grouped.items():
        case = case_map[case_id]
        valid = [r for r in rows if not r.error]
        predictions = [r.predicted_level for r in valid]
        unstable = len(set(predictions)) > 1
        majority = Counter(predictions).most_common(1)[0][0] if predictions else "ERROR"
        type_majority = Counter(r.predicted_type for r in valid).most_common(1)[0][0] if valid else "ERROR"
        if majority == case["label"] and type_majority == case["type"] and not unstable:
            continue
        if majority == "ERROR": kind = "接口错误"
        elif is_fraud(case["label"]) and not is_fraud(majority): kind = "漏报"
        elif not is_fraud(case["label"]) and is_fraud(majority): kind = "误报"
        elif majority != case["label"]: kind = "风险等级错误"
        elif type_majority != case["type"]: kind = "类型错误"
        else: kind = "不稳定"
        failures.append({"case_id": case_id, "failure_type": kind, "expected_level": case["label"],
            "majority_level": majority, "expected_type": case["type"], "majority_type": type_majority,
            "unstable": unstable, "tags": case.get("tags", []), "text": case["text"]})
    return failures


def propose_skills(failures: list[dict]) -> list[dict]:
    grouped = defaultdict(list)
    for failure in failures:
        grouped[failure["expected_type"]].append(failure)
    skills = []
    for index, (fraud_type, rows) in enumerate(sorted(grouped.items()), 1):
        instruction = SKILL_TEMPLATES.get(fraud_type)
        if not instruction:
            continue
        skills.append({"skill_id": f"SK{index:03d}", "name": f"{fraud_type}失败修复技能",
            "instruction": instruction, "source_cases": [r["case_id"] for r in rows],
            "failure_types": sorted(set(r["failure_type"] for r in rows)), "status": "candidate"})
    return skills


def stability(records: list[RunRecord]) -> dict:
    grouped = defaultdict(list)
    for record in records:
        if not record.error: grouped[record.case_id].append(record.predicted_level)
    unstable = [case_id for case_id, values in grouped.items() if len(set(values)) > 1]
    return {"case_count": len(grouped), "unstable_count": len(unstable),
        "stability_rate": round(1 - len(unstable) / len(grouped), 4) if grouped else 0,
        "unstable_case_ids": unstable}


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def run_v1(engine="llm", repeats=1, limit=0) -> Path:
    cases = load_cases()
    if limit: cases = cases[:limit]
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = Path("outputs") / f"v1_{stamp}"
    detector = FraudDetector() if engine == "rules" else LLMFraudDetector()
    baseline = run_cases(cases, detector, repeats, "baseline")
    failures = classify_failures(cases, baseline)
    skills = propose_skills(failures)
    enhanced = []
    if engine == "llm" and skills:
        enhanced = run_cases(cases, SkillEnhancedDetector(detector, skills), repeats, "enhanced")
    baseline_metrics = metrics(baseline)
    enhanced_metrics = metrics(enhanced) if enhanced else {}
    accepted = bool(enhanced and enhanced_metrics.get("f1", 0) >= baseline_metrics.get("f1", 0)
        and enhanced_metrics.get("false_positive_rate", 1) <= baseline_metrics.get("false_positive_rate", 0))
    for skill in skills: skill["status"] = "verified" if accepted else "rejected"
    report = {"run_id": stamp, "engine": engine, "repeats": repeats, "case_count": len(cases),
        "baseline_metrics": baseline_metrics, "baseline_stability": stability(baseline),
        "failure_count": len(failures), "failures": failures, "candidate_skills": skills,
        "enhanced_metrics": enhanced_metrics, "enhanced_stability": stability(enhanced) if enhanced else {},
        "skill_bundle_accepted": accepted}
    save_json(output / "report.json", report)
    save_json(output / "baseline_records.json", [asdict(r) for r in baseline])
    if enhanced: save_json(output / "enhanced_records.json", [asdict(r) for r in enhanced])
    save_json(output / "skills.json", {"version": 1, "updated_at": datetime.now().isoformat(), "skills": skills})
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return output
