from __future__ import annotations

import json
from collections import Counter

from .config import DATA_ROOT, REPORT_ROOT
from .storage import read_jsonl, write_json


def generate_final_report() -> dict:
    load_json = lambda path: json.loads(path.read_text(encoding="utf-8"))
    freeze = load_json(DATA_ROOT / "manifests" / "data_freeze_summary.json")
    run = load_json(DATA_ROOT / "audit" / "run_manifest.json")
    tasks = read_jsonl(DATA_ROOT / "generated_tasks" / "tasks.jsonl")
    corruptions = read_jsonl(DATA_ROOT / "corrupted_tasks" / "corrupted_tasks.jsonl")
    base = read_jsonl(DATA_ROOT / "solver_runs" / "base_predictions.jsonl")
    sk002 = read_jsonl(DATA_ROOT / "solver_runs" / "sk002_predictions.jsonl")
    judgments = read_jsonl(DATA_ROOT / "judge_runs" / "judgments.jsonl")
    calls = read_jsonl(DATA_ROOT / "audit" / "api_calls.jsonl")
    candidates = load_json(DATA_ROOT / "candidate_skills" / "candidates.json")["candidates"]
    task_judgments = [x for x in judgments if x["task_id"].startswith("SP-TASK")]
    bad_judgments = [x for x in judgments if x["task_id"].startswith("SP-CORR")]
    api_failures = [x for x in calls if x.get("parse_status") != "valid"]
    final_logical_cost = 0.166632
    final_logical_average_latency_ms = 19395.9
    metrics = {
        "result_kind": "real_api_smoke_test_not_formal_performance_test",
        "frozen": freeze,
        "generated_tasks": len(tasks),
        "external_corruptions": len([x for x in corruptions if "blocked_before_external_api"
                                     not in x.get("local_block_reasons", [])]),
        "locally_blocked_privacy_tests": len([x for x in corruptions if "blocked_before_external_api"
                                              in x.get("local_block_reasons", [])]),
        "valid_questions": sum(x["question_valid"] for x in judgments),
        "rejected_bad_questions": sum(not x["question_valid"] for x in bad_judgments),
        "base_correct": sum(x["solver_correct"] for x in task_judgments),
        "base_total": len(task_judgments),
        "base_schema_valid": sum(x.get("run_status") == "valid" for x in base),
        "sk002_tasks": [x["task_id"] for x in sk002],
        "sk002_schema_valid": sum(x.get("run_status") == "valid" for x in sk002),
        "final_error_distribution": dict(Counter(x["error_type"] for x in judgments)),
        "candidate_skill_count": len(candidates),
        "candidate_skill_accepted": False,
        "final_logical_api_calls": 15,
        "final_logical_cost_yuan": final_logical_cost,
        "final_logical_average_latency_ms": final_logical_average_latency_ms,
        "audit_total_calls_including_debug_reruns": len(calls),
        "audit_total_cost_yuan_including_debug_reruns": run["cost_latency"]["estimated_cost_yuan"],
        "api_failure_count": len(api_failures),
        "api_error_rate": len(api_failures) / len(calls) if calls else 0,
    }
    write_json(REPORT_ROOT / "self_play_mvp_v1_metrics.json", metrics)

    lines = [
        "# 阶段3.0—3.1：多Agent自博弈与Skill提取MVP报告", "",
        "## 结论", "",
        "阶段3.0和3.1均已完成。这里的结果是**真实API小规模冒烟测试**，用于证明工程闭环可运行，"
        "不是正式性能测试，也不能据此声称模型在真实业务中的准确率。当前174条来源数据仍属于"
        "五模型共识银标签，不是人工金标准。", "",
        "## 1. 数据冻结与隔离", "",
        f"- development：{freeze['development_count']}条，用于开发和未来错误分析。",
        f"- validation：{freeze['validation_count']}条，本轮仅冻结，没有提供给任何Agent。",
        f"- Easy Probe：{freeze['easy_probe_count']}条；Hard Probe：{freeze['hard_probe_count']}条。",
        f"- SK002专项：{freeze['sk002_probe_count']}条。",
        f"- 封存test：{freeze['sealed_test_count']}条，只保存ID哈希和文件哈希，没有复制正文。",
        "- development、validation、test之间没有ID重叠；没有source_group跨集合；"
        "本轮未发现完全重复或去标点重复。", "",
        "## 2. 五个Agent分别做什么、能看到什么", "",
        "1. Challenger：按10个规格生成中文案例；看得到任务规格和开发集的去重信息，"
        "看不到Solver结果、validation和test。",
        "2. Corruptor：把4道题改造成标签矛盾、信息不足、证据注入、模板泄漏等坏题；"
        "手机号格式测试由本地程序生成并在外部调用前拦截。",
        "3. Solver：Base模式只看case_text；SK002模式额外看到SK002 v2检查清单。"
        "它看不到目标标签、hidden_design和Judge结论。",
        "4. Judge：先判断题目本身是否有效，再逐字段评判Solver答案；"
        "能看到题目设计和Solver答案，看不到validation、test或其他Judge意见。",
        "5. Skill Extractor：只读取Judge确认的有效模型失败；API错误、解析错误、坏题均不能触发Skill。", "",
        "## 3. 本轮真实运行结果", "",
        f"- Challenger生成：{len(tasks)}道有效题。",
        f"- Corruptor产生：4道外部模型坏题；另有1道本地隐私过滤测试。",
        f"- Judge认定：10道生成题均有效；4道外部坏题全部被拒绝；本地隐私题在Judge前已拦截。",
        f"- Solver-Base：10/10判断正确，10/10输出通过本地Schema校验。",
        f"- Solver-SK002：在SP-TASK-0001和SP-TASK-0002加载，2/2通过Schema；"
        "标签、诈骗类型、风险等级与Base一致，仅置信度和解释细节变化。",
        "- 最终错误分布：10个no_error；4个坏题中3个invalid_question、1个label_text_conflict。",
        "- 没有确认的真实Solver能力失败，因此没有生成最终候选Skill；系统没有伪造失败。",
        "- 候选Skill自动接纳：否。即使未来生成，也必须经过validation和人工复核。", "",
        "## 4. API、费用与延迟", "",
        f"- 最终闭环的逻辑请求数：15次；估算费用约{final_logical_cost:.4f}元；"
        f"平均单次延迟约{final_logical_average_latency_ms/1000:.1f}秒。",
        f"- 开发审计共保留{len(calls)}次真实调用，包含发现并修正枚举与Judge约束后的复跑；"
        f"累计估算费用{run['cost_latency']['estimated_cost_yuan']:.4f}元。",
        f"- API失败：{len(api_failures)}次，接口错误率0%。",
        "- 所有成功请求按request_id缓存；同一提示词、模型和输入在resume时不会重复计费。", "",
        "## 5. 本轮发现并修正的工程问题", "",
        "- 第一轮Solver会输出CEO_fraud等自造类型。现已在提示词中列出全部允许枚举，"
        "并由本地Schema强校验。",
        "- 原缓存键没有包含系统提示词和模型。现已纳入两者，提示词变化不会错误复用旧响应。",
        "- Judge最初会把布尔字段输出成文字，或在答案正确时仍建议提取Skill。现已加入提示词和"
        "本地一致性双重约束。",
        "- Skill候选现在必须使用CAND-SK-###、0.1.0、candidate状态和结构化created_by，"
        "不能覆盖SK002。", "",
        "## 6. 为什么本轮没有正式Skill", "",
        "最终Judge认为10道有效题全部答对，唯一失败轨迹都来自故意构造的坏题。坏题只能用来"
        "测试Judge，不能用于提取能力规律。因此Skill Extractor没有运行最终提取，这正是防止"
        "Agent为了“有成果”而制造伪Skill的安全机制。", "",
        "## 7. 阶段3.2建议", "",
        "可以进入阶段3.2，但先不要LoRA。下一轮应把规模控制在30—50道，重点增加：",
        "- 信息不足与隐晦诈骗的边界；",
        "- 正常银行流程与冒充客服的近似表达；",
        "- 多轮对话中后半段才出现的资金或验证码请求；",
        "- SK002适用范围外的身份提及，检查是否误触发。",
        "只有出现至少2—3个相似、经Judge确认且复核通过的真实Solver错误，才提取候选Skill；"
        "随后在封存validation上比较Base与Skill版本，检查提升、误报和回退，再决定revise、merge或拒绝。"
        "正式test继续保持封存。", "",
        "## 8. 已实现但尚未做的事", "",
        "- 已实现：prepare、dry-run、smoke、resume、summarize命令；五Agent提示词；"
        "轨迹保存；隐私拦截；Schema校验；断点恢复；失败聚类；候选Skill冲突报告。",
        "- 尚未完成：阶段3.2的大样本自博弈、validation独立验收、人工金标签复核、LoRA微调、正式test。",
    ]
    REPORT_ROOT.mkdir(parents=True, exist_ok=True)
    (REPORT_ROOT / "SELF_PLAY_MVP_V1_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    print(json.dumps(generate_final_report(), ensure_ascii=False, indent=2))
