from __future__ import annotations

import json
import math
import statistics
from collections import Counter, defaultdict

from .core import OUT, REPORTS, duplicate_report, fleiss_kappa, read_jsonl


def main() -> None:
    votes = read_jsonl(OUT / "model_votes.jsonl")
    aggregated = read_jsonl(OUT / "aggregated_votes.jsonl")
    cases = {x["case_id"]: x for x in read_jsonl(OUT / "pilot_subset.jsonl")}
    valid = [x for x in votes if x.get("parse_status") == "valid"]

    raw_dir, normalized_dir = OUT / "raw", OUT / "normalized"
    raw_dir.mkdir(parents=True, exist_ok=True)
    normalized_dir.mkdir(parents=True, exist_ok=True)
    for row in votes:
        stem = f'{row["case_id"]}__{row["reviewer_id"]}.json'
        raw = {k: row.get(k) for k in (
            "run_id", "request_id", "case_id", "reviewer_id", "provider", "requested_model",
            "returned_model", "prompt_version", "timestamp", "temperature", "raw_response",
            "parse_status", "retry_count", "latency_ms", "input_tokens", "output_tokens",
            "estimated_cost", "error_type"
        )}
        (raw_dir / stem).write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
        if row.get("parse_status") == "valid":
            normalized = dict(row["parsed_response"])
            normalized.update({
                "reviewer_id": row["reviewer_id"], "requested_model": row["requested_model"],
                "returned_model": row["returned_model"],
                "source_quality_flags": row.get("source_quality_flags", []),
            })
            (normalized_dir / stem).write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")

    majority = {x["case_id"]: x["binary_label"] for x in aggregated}
    by_model = {}
    for rid in "ABCDE":
        rows = [x for x in votes if x["reviewer_id"] == rid]
        ok = [x for x in rows if x.get("parse_status") == "valid"]
        by_model[rid] = {
            "requested_model": rows[0]["requested_model"],
            "returned_models": sorted({x["returned_model"] for x in ok}),
            "valid": len(ok), "failures": len(rows) - len(ok),
            "label_distribution": dict(Counter(x["parsed_response"]["binary_label"] for x in ok)),
            "agreement_with_majority_rate": sum(
                x["parsed_response"]["binary_label"] == majority[x["case_id"]] for x in ok
            ) / max(1, len(ok)),
            "input_tokens": sum(x["input_tokens"] for x in ok),
            "output_tokens": sum(x["output_tokens"] for x in ok),
            "estimated_cost_yuan": round(sum(x["estimated_cost"] for x in ok), 4),
        }
    agreement_counts = Counter(x["agreement"] for x in aggregated)
    failures = [x for x in votes if x.get("parse_status") != "valid"]
    failure_types = Counter((x.get("error_type") or "unknown").split(":", 1)[0] for x in failures)
    latencies = [x["latency_ms"] for x in valid]
    easy = [x for x in aggregated if x["selection_reason"] == "stratified_easy_agreed"]
    hard = [x for x in aggregated if x["selection_reason"] == "stratified_hard_or_boundary_agreed"]
    dual = [x for x in aggregated if x["selection_reason"] == "dual_model_dispute"]
    source_flag_counts = Counter(f for x in aggregated for f in x.get("quality_flags", []))
    metrics = {
        "pilot_cases": len(aggregated), "valid_model_votes": len(valid), "expected_model_votes": 250,
        "agreement_counts": dict(agreement_counts),
        "overall_label_unanimous_rate": agreement_counts["unanimous"] / len(aggregated),
        "strong_majority_rate": agreement_counts["strong_majority"] / len(aggregated),
        "weak_majority_rate": agreement_counts["weak_majority"] / len(aggregated),
        "fleiss_kappa_label": fleiss_kappa(votes, ["fraud", "normal", "insufficient"]),
        "type_at_least_4_rate": sum(x["fraud_type_count"] >= 4 for x in aggregated) / len(aggregated),
        "risk_at_least_4_rate": sum(x["risk_level_count"] >= 4 for x in aggregated) / len(aggregated),
        "evidence_at_least_4_rate": sum(x["evidence_sufficiency_count"] >= 4 for x in aggregated) / len(aggregated),
        "human_review_count": sum(x["final_action"] == "human_review" for x in aggregated),
        "auto_candidate_count": sum(x["final_action"] == "auto_candidate" for x in aggregated),
        "human_review_rate": sum(x["final_action"] == "human_review" for x in aggregated) / len(aggregated),
        "dual_dispute_agreement_counts": dict(Counter(x["agreement"] for x in dual)),
        "easy_unanimous_rate": sum(x["agreement"] == "unanimous" for x in easy) / max(1, len(easy)),
        "hard_or_boundary_unanimous_rate": sum(x["agreement"] == "unanimous" for x in hard) / max(1, len(hard)),
        "api_error_rate": len(failures) / len(votes), "failure_types": dict(failure_types),
        "json_or_validation_failure_rate": sum(
            (x.get("error_type") or "").startswith(("ValueError", "JSONDecodeError")) for x in failures
        ) / len(votes),
        "latency_ms": {
            "mean": round(statistics.mean(latencies), 2),
            "p50": round(statistics.median(latencies), 2),
            "p95": round(sorted(latencies)[math.ceil(.95 * len(latencies)) - 1], 2),
        },
        "total_input_tokens": sum(x["input_tokens"] for x in valid),
        "total_output_tokens": sum(x["output_tokens"] for x in valid),
        "total_estimated_cost_yuan": round(sum(x["estimated_cost"] for x in valid), 4),
        "source_quality_flag_counts": dict(source_flag_counts),
        "by_model": by_model,
    }
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "five_model_pilot_metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    duplicates = duplicate_report()
    lines = [
        "# 中文金融欺诈数据五模型协同标注 Pilot 报告", "",
        "## 结论先行", "",
        f"实际审核50条案例，获得{len(valid)}/250条有效独立意见；"
        f"{agreement_counts['unanimous']}条5:0、{agreement_counts['strong_majority']}条4:1、"
        f"{agreement_counts['weak_majority']}条3:2，另有{agreement_counts['invalid_or_incomplete']}条有效票不足。",
        f"{metrics['human_review_count']}条进入真人复核，{metrics['auto_candidate_count']}条进入高置信候选池。"
        "候选标签仍不是人工金标准。", "",
        "## 数据与试验设计", "",
        "- 固定随机种子：20260727。",
        "- 50条由34条双模型争议、8条一致Easy案例、8条一致Hard/边界案例组成。",
        "- 封存test为0条，未用于提示词调整、投票、Skill更新或阈值选择。", "",
        "## 五个独立模型", "",
    ]
    for rid, x in by_model.items():
        lines.append(
            f"- {rid}：请求`{x['requested_model']}`，返回{','.join(x['returned_models']) or '无'}；"
            f"有效{x['valid']}，失败{x['failures']}，与多数一致率{x['agreement_with_majority_rate']:.2%}。"
        )
    lines += [
        "", "GPT请求别名解析为日期快照`gpt-5.4-mini-2026-03-17`，已记录实际版本；"
        "这属于对应快照解析，不作为错误模型路由。五个模型均由同一转发平台调用，因此不能宣称完全统计独立。", "",
        "## 一致性结果", "",
        f"- 标签5票一致率：{metrics['overall_label_unanimous_rate']:.2%}",
        f"- 标签Fleiss' Kappa：{metrics['fleiss_kappa_label']}",
        f"- 类型至少4票一致率：{metrics['type_at_least_4_rate']:.2%}",
        f"- 风险至少4票一致率：{metrics['risk_at_least_4_rate']:.2%}",
        f"- 证据充分性至少4票一致率：{metrics['evidence_at_least_4_rate']:.2%}",
        f"- Easy抽样5票一致率：{metrics['easy_unanimous_rate']:.2%}",
        f"- Hard/边界抽样5票一致率：{metrics['hard_or_boundary_unanimous_rate']:.2%}", "",
        "## 双模型34条争议的变化", "",
        f"五模型后分布：{metrics['dual_dispute_agreement_counts']}。"
        "五模型能够为部分原争议提供更稳定的候选意见，但信息不足、证据充分性、类型不足4票和风险不足4票仍需真人裁决。", "",
        "## 来源真实性与泄漏", "",
        f"- 来源质量标记：{metrics['source_quality_flag_counts'] or '未新增'}。",
        f"- 完全重复{len(duplicates['exact_duplicate_groups'])}组，归一化重复"
        f"{len(duplicates['normalized_duplicate_groups'])}组，近重复{len(duplicates['near_duplicate_pairs'])}对。",
        "- 五模型只能审核文本，不能证明公开来源或现实事件真实性；真实案例仍依赖source registry、官方链接与事实对齐记录。", "",
        "## API质量、费用与延迟", "",
        f"- API/结构化失败率：{metrics['api_error_rate']:.2%}；其中{metrics['failure_types']}。",
        f"- JSON或字段验证失败率：{metrics['json_or_validation_failure_rate']:.2%}。",
        f"- 输入Token：{metrics['total_input_tokens']}；输出Token：{metrics['total_output_tokens']}。",
        f"- 估算费用：{metrics['total_estimated_cost_yuan']}元。",
        f"- 平均/P50/P95延迟：{metrics['latency_ms']['mean']}/"
        f"{metrics['latency_ms']['p50']}/{metrics['latency_ms']['p95']}毫秒。",
        "- Gemini Pro的推理Token较多，是本轮主要成本来源；Qwen的逐字证据约束失败较多，失败票未计入多数。", "",
        "## 是否扩展到完整数据", "",
        "暂不直接扩展。先让两名组员独立复核35条人工队列，检查五模型在`insufficient`和证据充分性上的系统偏差；"
        "若人工结果支持当前规则，再扩展到全部非测试数据。", "",
        "## 是否立即LoRA", "",
        "不建议立即正式LoRA。本轮只是50条质量门控pilot，多数投票不是人工金标准。"
        "应先完成人工双审、扩充正常和困难负样本、补足少数诈骗类型并完成事件级划分；"
        "之后再做普通LLM、Skill、LoRA、LoRA+Skill和完整Agent的对照实验。", "",
        "## 组员下一步", "",
        "1. 两名组员分别填写人工复核表，不提前讨论。",
        "2. 完成后查看自动汇总，只讨论仍有分歧的案例。",
        "3. 最后再查看五模型参考页，避免被模型意见锚定。",
        "4. 项目负责人把最终结论合并为reviewed数据版本，不能直接覆盖原始数据。", "",
    ]
    (REPORTS / "FIVE_MODEL_PILOT_REPORT.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
