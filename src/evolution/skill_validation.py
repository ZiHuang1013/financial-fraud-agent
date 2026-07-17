"""候选技能逐条验证，防止技能捆绑掩盖回归。"""
import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from src.detector import LLMFraudDetector
from src.evolution.v1_loop import RunRecord, SkillEnhancedDetector, load_cases, metrics, run_cases, save_json
from src.evolution.v1_strict import TAXONOMY


def validate(report_dir: str | Path):
    folder = Path(report_dir)
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    baseline_rows = [RunRecord(**row) for row in json.loads((folder / "baseline_records.json").read_text(encoding="utf-8"))]
    cases = load_cases()
    case_map = {case["id"]: case for case in cases}
    baseline_map = {row.case_id: row for row in baseline_rows}
    detector = LLMFraudDetector(); detector.prompt += "\n\n" + TAXONOMY
    results = []
    for skill in report.get("candidate_skills", []):
        if "接口错误" in skill.get("failure_types", []):
            results.append({"skill_id": skill["skill_id"], "status": "rejected",
                "reason": "接口错误属于工程故障，不是可学习的模型失败"})
            continue
        expected_type = skill["name"].replace("失败修复技能", "")
        source_ids = set(skill.get("source_cases", []))
        heldout = [case for case in cases if case.get("split") == "test" and case["type"] == expected_type]
        easy = [case for case in cases if case.get("probe") == "easy"]
        selected = [case_map[i] for i in source_ids if i in case_map] + heldout + easy
        selected = list({case["id"]: case for case in selected}.values())
        enhanced = run_cases(selected, SkillEnhancedDetector(detector, [skill]), 1, f"validate-{skill['skill_id']}")
        baseline = [baseline_map[case["id"]] for case in selected if case["id"] in baseline_map and not baseline_map[case["id"]].error]
        source_enhanced = [row for row in enhanced if row.case_id in source_ids]
        easy_ids = {case["id"] for case in easy}
        easy_base = [row for row in baseline if row.case_id in easy_ids]
        easy_new = [row for row in enhanced if row.case_id in easy_ids]
        heldout_ids = {case["id"] for case in heldout}
        heldout_new = [row for row in enhanced if row.case_id in heldout_ids]
        fixed = all(row.correct_level and row.correct_type for row in source_enhanced if not row.error)
        heldout_ok = bool(heldout_new) and all(row.correct_level and row.correct_type for row in heldout_new if not row.error)
        base_all, new_all = metrics(baseline), metrics(enhanced)
        base_easy, new_easy = metrics(easy_base), metrics(easy_new)
        no_regression = (new_all.get("level_accuracy", 0) >= base_all.get("level_accuracy", 0)
            and new_easy.get("false_positive_rate", 1) <= base_easy.get("false_positive_rate", 0))
        accepted = fixed and heldout_ok and no_regression and not any(row.error for row in enhanced)
        results.append({"skill_id": skill["skill_id"], "name": skill["name"],
            "status": "verified" if accepted else "rejected",
            "source_fixed": fixed, "heldout_available": bool(heldout_new), "heldout_ok": heldout_ok,
            "no_regression": no_regression, "baseline_metrics": base_all, "enhanced_metrics": new_all,
            "baseline_easy_metrics": base_easy, "enhanced_easy_metrics": new_easy,
            "validation_case_ids": [case["id"] for case in selected],
            "records": [asdict(row) for row in enhanced]})
    audit = {"audited_at": datetime.now().isoformat(), "policy": {
        "exclude_interface_errors": True, "require_source_fix": True,
        "require_heldout_same_type": True, "forbid_level_or_easy_probe_regression": True},
        "original_bundle_accepted": report.get("skill_bundle_accepted"), "skills": results}
    save_json(folder / "skill_validation.json", audit)
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return audit
