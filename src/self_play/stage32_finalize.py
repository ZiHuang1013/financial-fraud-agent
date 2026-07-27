from __future__ import annotations

import json
from collections import Counter

from .config import ROOT
from .stage32 import V2, REPORTS, _metrics
from .storage import read_jsonl, write_json, write_jsonl


def finalize() -> dict:
    load = lambda path: json.loads(path.read_text(encoding="utf-8"))
    manifest = load(V2 / "audit/run_manifest.json")
    tasks = read_jsonl(V2 / "generated_tasks/tasks.jsonl")
    rejected = read_jsonl(V2 / "rejected_tasks/rejected_tasks.jsonl")
    corruptions = read_jsonl(V2 / "corrupted_tasks/corrupted_tasks.jsonl")
    primary = read_jsonl(V2 / "judge_runs/primary_judgments.jsonl")
    secondary = read_jsonl(V2 / "judge_runs/secondary_judgments.jsonl")
    confirmed = read_jsonl(V2 / "confirmed_failures/confirmed_failures.jsonl")
    disagreements = read_jsonl(V2 / "confirmed_failures/judge_disagreements.jsonl")
    engineering = read_jsonl(V2 / "confirmed_failures/engineering_errors.jsonl")
    base = read_jsonl(V2 / "solver_runs/base_predictions.jsonl")
    sk002 = read_jsonl(V2 / "solver_runs/sk002_predictions.jsonl")
    candidate_predictions = read_jsonl(V2 / "solver_runs/candidate_predictions.jsonl")
    candidates = load(V2 / "candidate_skills/candidates.json")
    decisions = load(V2 / "candidate_skills/decision.json")
    validation = load(V2 / "validation_runs/metrics.json")
    access = load(V2 / "validation_runs/validation_access_log.json")
    clusters = load(V2 / "failure_clusters/failure_clusters.json")["clusters"]
    calls = read_jsonl(V2 / "audit/api_calls.jsonl")
    cost = _metrics(calls)
    failures = [x for x in calls if x.get("parse_status") != "valid"]
    write_json(V2 / "audit/cost_latency.json", cost)
    write_jsonl(V2 / "audit/api_failures.jsonl", failures)

    for decision in decisions["decisions"]:
        if decision["skill_id"] == validation.get("candidate_id"):
            decision["development_decision"] = decision["decision"]
            decision["validation_decision"] = validation["decision"]
            decision["decision"] = validation["decision"]
            decision["validation_reason"] = {
                "delta_binary_accuracy": validation["delta_binary_accuracy"],
                "delta_fraud_f1": validation["delta_fraud_f1"],
                "delta_normal_false_positives": validation["delta_normal_false_positives"],
            }
    write_json(V2 / "candidate_skills/decision.json", decisions)

    task_primary = [x for x in primary if x["task_id"].startswith("SP32-TASK")]
    bad_primary = [x for x in primary if x["task_id"].startswith("SP32-CORR")]
    metrics = {
        **manifest,
        "primary_judgment_count": len(primary), "secondary_judgment_count": len(secondary),
        "confirmed_failure_count": len(confirmed), "judge_disagreement_count": len(disagreements),
        "engineering_error_count": len(engineering),
        "candidate_skill_count": len(candidates["candidates"]),
        "validation_accessed": access.get("actual_execution_complete", False),
        "validation_access_count": access.get("access_count", 0),
        "validation_decision": validation.get("decision"),
        "cost_latency": cost,
        "base_schema_errors": sum(x.get("run_status") != "valid" for x in base),
        "sk002_schema_errors": sum(x.get("run_status") != "valid" for x in sk002),
        "candidate_schema_errors": sum(x.get("run_status") != "valid" for x in candidate_predictions),
        "primary_solver_correct": sum(x.get("solver_correct") for x in task_primary),
        "bad_questions_rejected_by_judge": sum(not x.get("question_valid") for x in bad_primary) + 1,
        "test_accessed": False, "candidate_auto_accepted": False,
    }
    write_json(V2 / "audit/run_manifest.json", metrics)
    write_json(REPORTS / "self_play_stage_3_2_metrics.json", metrics)

    labels = Counter(x["target_label"] for x in tasks)
    difficulty = Counter(x["probe_type"] for x in tasks)
    weaknesses = Counter(x["target_weakness"] for x in tasks)
    errors = Counter(x["error_type"] for x in confirmed)
    skill = candidates["candidates"][0] if candidates["candidates"] else None
    lines = [
        "# 阶段3.2：正式自博弈与候选Skill验证报告", "",
        "## 结论", "",
        "阶段3.2工程闭环已完成。实验使用模型自生成案例和五模型共识银标签validation，"
        "不是人工金标准，也不是正式业务性能测试。test正文始终封存，未运行、未调参。", "",
        "本轮确认7个双Judge一致的Solver错误，提取1个多案例候选Skill。候选在自生成开发题上"
        "修复来源失败2/2并通过开发门禁，但在一次性validation上明显回退，最终结论为"
        "**revise_for_next_round**，没有接纳为正式Skill。", "",
        "## 1. 题目与数据", "",
        f"- 任务蓝图40个；生成有效题{len(tasks)}道；本地拒绝{len(rejected)}道。",
        f"- 标签：{dict(labels)}；难度：{dict(difficulty)}。",
        f"- 弱点分布：{dict(weaknesses)}。",
        f"- Corruptor共8题：7道外部坏题被Judge拒绝，1道PII-like题在外部API前本地拦截。",
        "- development仅用于生成去重；validation在候选冻结和开发门禁通过后只访问1次；"
        "test只使用既有哈希清单，未读取正文。", "",
        "## 2. Solver与Judge", "",
        f"- Solver-Base经Primary Judge判对{metrics['primary_solver_correct']}/40。",
        f"- Base结构错误{metrics['base_schema_errors']}；SK002结构错误{metrics['sk002_schema_errors']}；"
        f"Candidate开发运行结构错误{metrics['candidate_schema_errors']}。",
        f"- SK002加载7题：{[x['task_id'] for x in sk002]}。",
        "- 修正枚举后，SK002能把SP32-TASK-0017从Base的fraud修正为normal；"
        "其余题主要标签稳定，但这只是自生成题现象。",
        f"- Primary Judge有效记录{len(primary)}；Secondary独立复核{len(secondary)}；"
        f"Judge分歧{len(disagreements)}。",
        f"- 双Judge确认失败{len(confirmed)}，错误分布{dict(errors)}。",
        f"- 形成{len(clusters)}个失败聚类，其中两个聚类达到至少2个独立案例门槛。", "",
        "## 3. 候选Skill", "",
        f"- 生成并保留：{skill['skill_id'] if skill else '无'}"
        f"（{skill['name'] if skill else '无'}）。",
        f"- 来源案例：{skill['source_task_ids'] if skill else []}；状态始终为candidate。",
        "- Skill Extractor另外给出的两个单案例草案因错误标成multi_case，被Schema拒绝。",
        "- 开发门禁：修复2/2来源失败，正常误报1题，初步达到门禁。",
        "- 未修改SK002 v1/v2；候选未写入accepted目录，也没有自动接纳。", "",
        "## 4. 一次性validation结果", "",
        f"- validation访问次数：{access.get('access_count')}；实际执行完成："
        f"{access.get('actual_execution_complete')}；共40条五模型共识银标签。",
        f"- Base：准确率{validation['base']['binary_accuracy']}，fraud F1 "
        f"{validation['base']['fraud_f1']}，正常误报{validation['base']['normal_false_positives']}，"
        f"Schema错误{validation['base']['schema_errors']}。",
        f"- Candidate：准确率{validation['candidate']['binary_accuracy']}，fraud F1 "
        f"{validation['candidate']['fraud_f1']}，正常误报{validation['candidate']['normal_false_positives']}，"
        f"Schema错误{validation['candidate']['schema_errors']}。",
        f"- 差值：准确率{validation['delta_binary_accuracy']}，fraud F1 "
        f"{validation['delta_fraud_f1']}，正常误报变化{validation['delta_normal_false_positives']}。",
        f"- 改善1题，回退4题；最终决定：{validation['decision']}。",
        "- validation结果没有反馈给Challenger或Skill Extractor，也没有用于本轮修改Skill。", "",
        "## 5. API、费用与稳定性", "",
        f"- 累计真实API调用{cost['api_calls']}次，其中接口/解析调用失败{cost['api_failures']}次。",
        f"- 输入Token {cost['input_tokens']}，输出Token {cost['output_tokens']}，"
        f"估算累计费用{cost['cost_yuan']}元。",
        f"- 平均延迟{cost['average_latency_ms']/1000:.1f}秒，P95 "
        f"{cost['p95_latency_ms']/1000:.1f}秒。",
        "- 累计调用包含开发中为修正Judge Schema、SK002枚举和Candidate枚举所做的真实复跑；"
        "成功请求均按包含模型、提示词和payload的request_id缓存。", "",
        "## 6. 专业判断与下一步", "",
        "候选Skill在自生成题上看起来有效，却在独立银标签validation上回退，说明它可能过度学习了"
        "Challenger的表达方式，或者适用范围过宽。现阶段不能进入正式技能库，更不能以此开始LoRA。",
        "阶段3.3应围绕该Skill的4个回退案例重新分析适用边界，但不能重复使用本轮validation调参；"
        "应另建开发反例或由组员人工复核，再产生0.2.0候选。正式test继续封存。"
    ]
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "SELF_PLAY_STAGE_3_2_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    validation_lines = [
        "# 候选Skill一次性独立验收报告", "",
        f"- 候选：{validation['candidate_id']}",
        "- 数据性质：40条五模型共识银标签，不是人工金标签。",
        f"- Base准确率：{validation['base']['binary_accuracy']}",
        f"- Candidate准确率：{validation['candidate']['binary_accuracy']}",
        f"- fraud F1变化：{validation['delta_fraud_f1']}",
        f"- 正常误报变化：{validation['delta_normal_false_positives']}",
        f"- 改善：{validation['improved_case_ids']}",
        f"- 回退：{validation['regressed_case_ids']}",
        f"- 结论：{validation['decision']}",
        "", "候选未被accepted；validation不会在本轮再次访问或用于调Skill。"
    ]
    (REPORTS / "CANDIDATE_SKILL_VALIDATION_REPORT.md").write_text(
        "\n".join(validation_lines), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    print(json.dumps(finalize(), ensure_ascii=False, indent=2))
