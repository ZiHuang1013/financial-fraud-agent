"""V1正式编排：固定类别词表、开发/测试隔离、Hard/Easy 双重验收。"""
import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from src.detector import FraudDetector, LLMFraudDetector
from src.evolution.v1_loop import SkillEnhancedDetector, classify_failures, load_cases, metrics, propose_skills, run_cases, save_json, stability

TAXONOMY = """
V1实验使用固定类别词表。fraud_type 必须且只能从以下九项中原样选择：
冒充客服诈骗、虚假投资理财诈骗、刷单返利诈骗、冒充熟人或领导诈骗、公检法诈骗、贷款或征信诈骗、钓鱼或账户盗用、票务或游戏交易诈骗、正常交易。
当 risk_level 为低风险时 fraud_type 必须输出“正常交易”。不得创造近义类别或使用斜杠组合类别。
"""

def pick(records, cases, key, value):
    ids = {case["id"] for case in cases if case.get(key) == value}
    return [record for record in records if record.case_id in ids]

def clean_failures(failures):
    return [item for item in failures if not (item["expected_level"] == "低风险" and item["failure_type"] == "类型错误")]

def run_strict(engine="llm", repeats=1, limit=0):
    cases = load_cases()
    if limit: cases = cases[:limit]
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = Path("outputs") / f"v1_strict_{stamp}"
    detector = FraudDetector() if engine == "rules" else LLMFraudDetector()
    if engine == "llm": detector.prompt += "\n\n" + TAXONOMY
    baseline = run_cases(cases, detector, repeats, "baseline")
    dev_cases = [case for case in cases if case.get("split") == "dev"]
    failures = clean_failures(classify_failures(dev_cases, pick(baseline, cases, "split", "dev")))
    skills = propose_skills(failures)
    enhanced = run_cases(cases, SkillEnhancedDetector(detector, skills), repeats, "enhanced") if engine == "llm" and skills else []
    base_test = metrics(pick(baseline, cases, "split", "test"))
    new_test = metrics(pick(enhanced, cases, "split", "test")) if enhanced else {}
    base_easy = metrics(pick(baseline, cases, "probe", "easy"))
    new_easy = metrics(pick(enhanced, cases, "probe", "easy")) if enhanced else {}
    accepted = bool(enhanced and new_test.get("f1", 0) >= base_test.get("f1", 0)
                    and new_easy.get("false_positive_rate", 1) <= base_easy.get("false_positive_rate", 0))
    for skill in skills: skill["status"] = "verified" if accepted else "rejected"
    report = {"run_id": stamp, "engine": engine, "repeats": repeats, "case_count": len(cases),
        "method": "dev-only skill extraction; held-out test acceptance; fixed fraud taxonomy",
        "baseline_metrics": metrics(baseline), "baseline_test_metrics": base_test,
        "baseline_hard_metrics": metrics(pick(baseline, cases, "probe", "hard")), "baseline_easy_metrics": base_easy,
        "baseline_stability": stability(baseline), "failure_count": len(failures), "failures": failures,
        "candidate_skills": skills, "enhanced_metrics": metrics(enhanced) if enhanced else {},
        "enhanced_test_metrics": new_test, "enhanced_hard_metrics": metrics(pick(enhanced, cases, "probe", "hard")) if enhanced else {},
        "enhanced_easy_metrics": new_easy, "enhanced_stability": stability(enhanced) if enhanced else {},
        "skill_bundle_accepted": accepted}
    save_json(output / "report.json", report)
    save_json(output / "baseline_records.json", [asdict(row) for row in baseline])
    if enhanced: save_json(output / "enhanced_records.json", [asdict(row) for row in enhanced])
    save_json(output / "skills.json", {"version": 1, "updated_at": datetime.now().isoformat(), "skills": skills})
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return output
