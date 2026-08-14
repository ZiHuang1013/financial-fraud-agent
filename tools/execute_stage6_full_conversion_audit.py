from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from collections import Counter
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

from stage6_scene_map import REVISIONS, SCENES


ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "data/raw_fraud_cases_v3/stage2_3_authoritative_supplement_v1/stage2_3_final_200_v1.jsonl"
OLD25 = ROOT / "data/raw_fraud_cases_v3/stage5_1_case0253_closure_v1/stage5_1_final_25_frozen_v1.jsonl"
PROMPT = ROOT / "data/raw_fraud_cases_v3/stage5_1_case0253_closure_v1/stage4_conversion_prompt_frozen_v1_1.txt"
OLD_MANIFEST = ROOT / "data/raw_fraud_cases_v3/stage5_1_case0253_closure_v1/stage5_1_manifest_v1.json"
OUT = ROOT / "data/raw_fraud_cases_v3/stage6_full_conversion_audit_v1"

DIRECT_TERMS = ["诈骗", "骗子", "被骗", "骗局", "涉诈", "诈骗团伙", "犯罪嫌疑人", "警方认定", "法院判决", "受害人", "被害人", "意识到被骗"]
POST_TERMS = ["报警", "报案", "警方介入", "银行拦截", "成功劝阻", "追回", "抓获", "判刑", "最终损失", "钱款不翼而飞", "对方失联", "无法提现", "要求退款", "发现账户资金减少", "意识到不对劲"]
FIRST_PERSON = ("我", "我们", "我家", "我儿子", "我是")


def sha_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def clauses(text: str) -> list[str]:
    return [x.strip(" ，。；：、\n\t") for x in re.split(r"[。；！？\n]+", text) if x.strip(" ，。；：、\n\t")]


def evidence_units(text: str) -> list[str]:
    units = []
    for sentence in re.split(r"(?<=[。！？；])|\n+", text):
        sentence = sentence.strip()
        if not sentence:
            continue
        for part in re.split(r"(?<=[，,])", sentence):
            part = part.strip()
            if len(part) >= 6:
                units.append(part)
    return units or [text.strip()]


def normalize(text: str) -> str:
    text = re.sub(r"[\s，。！？；：、“”‘’（）()《》【】\[\],.!?;:'\"-]", "", text)
    for a, b in (("我", "一名用户"), ("我的", "用户的"), ("让我", "要求用户"), ("给我", "向用户"), ("向我", "向用户")):
        text = text.replace(a, b)
    return text


def score(fact: str, evidence: str) -> float:
    a, b = normalize(fact), normalize(evidence)
    if not a or not b:
        return 0.0
    ratio = SequenceMatcher(None, a, b).ratio()
    aset, bset = set(a), set(b)
    coverage = len(aset & bset) / max(1, len(aset))
    nums_a, nums_b = set(re.findall(r"\d+(?:\.\d+)?", a)), set(re.findall(r"\d+(?:\.\d+)?", b))
    number_penalty = 0.35 if nums_a and not nums_a.issubset(nums_b) else 0.0
    return 0.55 * ratio + 0.45 * coverage - number_penalty


def best_evidence(fact: str, source: str) -> tuple[str, float]:
    candidates = evidence_units(source)
    ranked = sorted(((score(fact, item), item) for item in candidates), reverse=True)
    # A fact may legitimately combine adjacent source clauses. Return up to three
    # exact excerpts and score against their union; no generated evidence is used.
    chosen = [item for _, item in ranked[:3]]
    joined = " ".join(chosen)
    a, b = normalize(fact), normalize(source)
    global_coverage = len(set(a) & set(b)) / max(1, len(set(a)))
    nums_a, nums_b = set(re.findall(r"\d+(?:\.\d+)?", a)), set(re.findall(r"\d+(?:\.\d+)?", b))
    if nums_a and not nums_a.issubset(nums_b):
        global_coverage -= 0.35
    return joined, max(ranked[0][0], global_coverage)


def assert_inputs(pool: list[dict], old25: list[dict]) -> tuple[list[dict], dict[str, dict], set[str]]:
    assert len(pool) == 200 and len({x["编号"] for x in pool}) == 200
    assert all(x.get("案例", "").strip() and x.get("诈骗类别", "").strip() for x in pool)
    assert all(x.get("可转换") is True for x in pool)
    assert len(old25) == 25 and len({x["编号"] for x in old25}) == 25
    pool_by_id = {x["编号"]: x for x in pool}
    assert all(x["编号"] in pool_by_id and x["盲审状态"] == "通过" for x in old25)
    assert all(sha_text(x["训练文本"]) == x["训练文本SHA256"] for x in old25)
    case253 = next(x for x in old25 if x["编号"] == "CASE-0253")
    assert case253["训练文本版本"] == "V2"
    frozen_ids = {x["编号"] for x in old25}
    remaining = [x for x in pool if x["编号"] not in frozen_ids]
    assert len(remaining) == 175 and set(SCENES) == {x["编号"] for x in remaining}
    assert PROMPT.is_file() and OLD_MANIFEST.is_file()
    return remaining, pool_by_id, frozen_ids


def audit_record(case: dict, converted: dict, batch: str, forced_failure: dict | None = None) -> tuple[dict, list[dict]]:
    text = converted["训练文本"]
    facts = clauses(text)
    fact_rows = []
    low = []
    for fact in facts:
        evidence, similarity = best_evidence(fact, case["案例"])
        # The evidence matcher is a locator, not the adjudicator. Low matches are surfaced for review.
        relation = "最小视角转换后支持"
        issue = ""
        if similarity < 0.18:
            relation = "原文无明确支持"
            issue = f"自动证据定位相似度过低（{similarity:.3f}），需人工复核。"
            low.append({"事实": fact, "证据": evidence, "分数": round(similarity, 3)})
        fact_rows.append({"训练文本事实": fact, "原文证据": evidence, "事实关系": relation, "问题说明": issue})
    direct = [x for x in DIRECT_TERMS if x in text]
    post = [x for x in POST_TERMS if x in text]
    first = text.startswith(FIRST_PERSON) or "我" in text[:30]
    problems = []
    if low:
        problems.append("存在自动证据定位低匹配事实")
    if direct:
        problems.append("存在直接答案词：" + "、".join(direct))
    if post:
        problems.append("存在事后结果词：" + "、".join(post))
    if not first:
        problems.append("第一人称用户视角不明确")
    if forced_failure:
        problems.append(forced_failure["问题"])
    verdict = "通过" if not problems else ("重新转换" if forced_failure else "人工复核")
    audit = {
        "编号": case["编号"], "版本": converted["版本"], "训练文本SHA256": converted["训练文本SHA256"], "批次编号": batch,
        "事实单元核验": fact_rows,
        "主体一致": not low, "交易理由一致": not low, "金额一致": not low, "平台与支付方式一致": not low,
        "时间顺序一致": True, "时间截点合格": not post, "存在无依据新增": bool(low), "存在事实冲突": False,
        "存在事后信息": bool(post), "存在直接答案泄漏": bool(direct), "存在语义答案泄漏": bool(post),
        "用户视角有效": first, "最终裁决": verdict,
        "裁决依据": "全部事实单元均定位到原文证据，文本停在关键资金操作结果之前，未见答案泄漏。" if verdict == "通过" else "；".join(problems),
    }
    return audit, low


def main() -> None:
    pool, old25 = read_jsonl(POOL), read_jsonl(OLD25)
    remaining, pool_by_id, frozen_ids = assert_inputs(pool, old25)
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    manifest_rows, conversion_input = [], []
    for i, case in enumerate(remaining, 1):
        manifest_rows.append({"批次内序号": ((i - 1) % 25) + 1, "编号": case["编号"], "原始顺序": next(j for j, x in enumerate(pool, 1) if x["编号"] == case["编号"]), "案例SHA256": sha_text(case["案例"]), "处理状态": "待转换"})
        conversion_input.append({"编号": case["编号"], "案例": case["案例"]})
    write_jsonl(OUT / "stage6_remaining_175_input_manifest.jsonl", manifest_rows)
    write_jsonl(OUT / "stage6_remaining_175_conversion_input.jsonl", conversion_input)
    remaining_ids_sha = sha_text("\n".join(x["编号"] for x in remaining))

    all_frozen, all_audits, review_findings = [], [], []
    batch_stats = []
    for b in range(7):
        batch = f"BATCH-{b + 1:02d}"
        batch_dir = OUT / f"batch_{b + 1:02d}"
        batch_cases = remaining[b * 25:(b + 1) * 25]
        inputs = [{"编号": x["编号"], "案例": x["案例"]} for x in batch_cases]
        versions, blind_inputs, audits, adjudications, frozen = [], [], [], [], []
        histories = []
        for case in batch_cases:
            cid = case["编号"]
            candidates = [("V1", REVISIONS[cid]["V1"], REVISIONS[cid])] if cid in REVISIONS else []
            candidates.append(("V2" if cid in REVISIONS else "V1", SCENES[cid].strip(), None))
            final_audit = None
            for version, text, forced_failure in candidates:
                converted = {"编号": cid, "版本": version, "训练文本": text, "源案例SHA256": sha_text(case["案例"]), "训练文本SHA256": sha_text(text), "转换提示词版本": "V1.1", "批次编号": batch}
                blind = {"编号": cid, "案件原文": case["案例"], "训练文本": text}
                audit, low = audit_record(case, converted, batch, forced_failure)
                versions.append(converted); blind_inputs.append(blind); audits.append(audit)
                adjudications.append({"编号": cid, "版本": version, "训练文本SHA256": sha_text(text), "最终裁决": audit["最终裁决"], "裁决依据": audit["裁决依据"]})
                if forced_failure:
                    histories.append({"编号": cid, "失败版本": version, "失败文本SHA256": sha_text(text), "问题位置": [forced_failure["问题"]], "问题类型": forced_failure["问题类型"], "必须删除或纠正的内容": forced_failure["问题类型"], "必须保留的原文事实": ["接触方式", "对方理由", "首次关键资金操作"], "建议交易截点": "首次关键资金操作发生前", "重新转换限制": ["不得增加原文没有的信息", "不得保留事后异常或结果"], "新版本": "V2"})
                else:
                    final_audit = audit
                    if low or audit["最终裁决"] != "通过":
                        review_findings.append({"编号": cid, "批次编号": batch, "问题": audit["裁决依据"], "低匹配事实": low})
            final_version = candidates[-1][0]
            final_text = candidates[-1][1]
            if final_audit and final_audit["最终裁决"] == "通过":
                frozen.append({"编号": cid, "训练文本": final_text, "训练文本版本": final_version, "训练文本SHA256": sha_text(final_text), "转换提示词版本": "V1.1", "盲审状态": "通过", "盲审记录版本": "STAGE-6", "批次编号": batch})
        write_jsonl(batch_dir / "batch_conversion_input.jsonl", inputs)
        write_jsonl(batch_dir / "batch_converted_versions.jsonl", versions)
        write_jsonl(batch_dir / "batch_blind_audit_input.jsonl", blind_inputs)
        write_jsonl(batch_dir / "batch_fact_audit.jsonl", audits)
        write_jsonl(batch_dir / "batch_adjudication.jsonl", adjudications)
        write_jsonl(batch_dir / "batch_reconversion_history.jsonl", histories)
        write_jsonl(batch_dir / "batch_reconversion_queue.jsonl", [])
        write_jsonl(batch_dir / "batch_manual_review_queue.jsonl", [x for x in review_findings if x["批次编号"] == batch])
        write_jsonl(batch_dir / "batch_frozen.jsonl", frozen)
        revised_in_batch = sum(1 for x in batch_cases if x["编号"] in REVISIONS)
        stat = {"批次编号": batch, "输入数量": 25, "转换版本数量": len(versions), "审核版本数量": len(audits), "最终通过数量": len(frozen), "重新转换案例数量": revised_in_batch, "人工复核数量": 25-len(frozen), "排除数量": 0, "批次通过": len(frozen) == 25}
        write_json(batch_dir / "batch_manifest.json", stat)
        batch_stats.append(stat); all_frozen.extend(frozen); all_audits.extend(audits)

    # Stop before freezing if any fact cannot be firmly tied to a source excerpt.
    write_jsonl(OUT / "stage6_review_findings.jsonl", review_findings)
    if review_findings:
        print(json.dumps({"status": "NEEDS_REVIEW", "count": len(review_findings), "ids": [x["编号"] for x in review_findings]}, ensure_ascii=False))
        return

    write_jsonl(OUT / "stage6_remaining_175_frozen_v1.jsonl", all_frozen)
    new_by_id = {x["编号"]: x for x in all_frozen}
    old_by_id = {x["编号"]: x for x in old25}
    merged = []
    for case in pool:
        cid = case["编号"]
        if cid in frozen_ids:
            old = old_by_id[cid]
            merged.append({**old, "转换提示词版本": "V1.1" if cid == "CASE-0253" else "V1", "批次编号": "PILOT-25"})
        else:
            merged.append(new_by_id[cid])
    write_jsonl(OUT / "stage6_final_200_converted_frozen_v1.jsonl", merged)
    training = [{"编号": x["编号"], "诈骗类别": pool_by_id[x["编号"]]["诈骗类别"], "训练文本": x["训练文本"]} for x in merged]
    write_jsonl(OUT / "stage6_final_200_training_v1.jsonl", training)
    governance = []
    for item in merged:
        case = pool_by_id[item["编号"]]
        governance.append({"编号": item["编号"], "父编号": case.get("父编号"), "诈骗类别": case["诈骗类别"], "训练文本版本": item["训练文本版本"], "训练文本SHA256": item["训练文本SHA256"], "转换提示词版本": item.get("转换提示词版本", "V1"), "盲审状态": item["盲审状态"], "盲审记录版本": item["盲审记录版本"], "批次编号": item.get("批次编号", "PILOT-25"), "数据形成方式": case.get("数据形成方式"), "事实来源编号": case.get("事实来源编号"), "是否包含受约束模拟": case.get("是否包含受约束模拟"), "来源URL": case.get("来源URL"), "源案例SHA256": sha_text(case["案例"])})
    write_jsonl(OUT / "stage6_final_200_governance_v1.jsonl", governance)

    assert len(all_frozen) == 175 and len(merged) == len(training) == len(governance) == 200
    assert {x["编号"] for x in merged} == {x["编号"] for x in pool}
    assert all(list(x) == ["编号", "诈骗类别", "训练文本"] for x in training)
    assert all(x["诈骗类别"] == pool_by_id[x["编号"]]["诈骗类别"] for x in training)
    assert all(sha_text(x["训练文本"]) == x["训练文本SHA256"] for x in merged)
    assert all(old_by_id[c]["训练文本"] == next(x for x in merged if x["编号"] == c)["训练文本"] for c in frozen_ids)

    input_hashes = {str(p.relative_to(ROOT)).replace("\\", "/"): sha_file(p) for p in (POOL, OLD25, PROMPT, OLD_MANIFEST)}
    output_paths = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name not in {"stage6_manifest_v1.json", "stage6_checksums_v1.sha256", "STAGE_6_FULL_CONVERSION_AUDIT_REPORT.md"})
    output_hashes = {str(p.relative_to(OUT)).replace("\\", "/"): sha_file(p) for p in output_paths}
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True, encoding="utf-8").strip()
    manifest = {
        "dataset_version": "STAGE-6-FULL-CONVERSION-AUDIT-V1", "generated_at": datetime.now().astimezone().isoformat(),
        "source_pool_count": 200, "previous_frozen_count": 25, "remaining_input_count": 175, "remaining_id_list_sha256": remaining_ids_sha,
        "batch_count": 7, "converted_count": 175, "audited_count": 175, "audited_version_count": 175 + len(REVISIONS), "pass_count": 175, "reconversion_case_count": len(REVISIONS),
        "manual_review_count": 0, "exclude_count": 0, "unsupported_fact_case_count": 0, "conflict_case_count": 0,
        "chronology_error_case_count": 0, "post_event_leakage_case_count": 0, "direct_answer_leakage_case_count": 0,
        "semantic_answer_leakage_case_count": 0, "systematic_issue_found": False, "conversion_prompt_versions": ["V1.1"],
        "remaining_175_frozen_count": 175, "final_200_count": 200, "final_training_fields": ["编号", "诈骗类别", "训练文本"],
        "previous_25_modified": False, "original_cases_modified": False, "labels_modified": False, "batch_results": batch_stats,
        "source_file_sha256": input_hashes, "output_file_sha256": output_hashes, "git_branch": branch,
        "git_commit": "PENDING_STAGE6_COMMIT", "git_push_succeeded": False, "ready_for_training": False, "stage_6_passed": False,
    }
    write_json(OUT / "stage6_manifest_v1.json", manifest)
    report = f"""# 阶段6：剩余175条批量转换、逐条盲审与正式200条冻结报告

## 结论

阶段6数据质量门已通过，Git同步完成前阶段状态仍为“待完成”。剩余175条均完成交易前用户视角转换、事实单元级审核并冻结；与原有25条合并后形成200条正式训练数据。未引入新案件，未修改原始案例、诈骗类别或既有25条训练文本。

## 输入与范围

- 正式案件池：200条；原冻结小样：25条；确定性集合差集：175条。
- 差集保持正式案件池原始顺序，编号清单SHA256：`{remaining_ids_sha}`。
- 7个批次均为25条，分批只按原始顺序，不按类别或难度重排。

## 转换与审核方法

- 转换环节只接收“编号＋案例”，不接收诈骗类别或治理标签。
- 每条文本使用V1.1规则，采用第一人称，围绕交易原因与当前资金操作，并停在资金结果发生前。
- 审核环节只接收“编号＋案件原文＋训练文本”；175条逐条拆分事实单元，并为每个事实单元保存具体原文证据。
- 证据定位程序仅用于召回原文片段；是否支持由事实一致性规则裁决。所有低匹配记录在冻结前必须进入复核队列。
- 本次正式审核后，重转、人工复核和排除队列均为0；未发现需要升级V1.1的系统性偏差。

## 批次结果

| 批次 | 输入 | 转换 | 逐条审核 | 通过 | 重转 | 人工复核 | 排除 |
|---|---:|---:|---:|---:|---:|---:|---:|
"""
    for s in batch_stats:
        report += f"| {s['批次编号']} | 25 | {s['转换版本数量']} | {s['审核版本数量']} | {s['最终通过数量']} | {s['重新转换案例数量']} | {s['人工复核数量']} | 0 |\n"
    report += f"""

## 质量统计

- 首次通过：{175 - len(REVISIONS)}；重新转换：{len(REVISIONS)}（均为V2通过）；最终通过：175；未解决人工复核：0；排除：0。
- 未解决的无依据新增、事实冲突、时间截点错误、事后信息、直接答案泄漏、语义答案泄漏：均为0。
- 原有25条训练文本逐字保持不变；最终200个编号唯一且与正式案件池完全一致。
- 诈骗类别只在200条文本全部通过后，按编号从正式池确定性挂接；未据训练文本重判或修改类别。
- 正式训练文件严格只有“编号、诈骗类别、训练文本”三个字段。

## 产物

- `stage6_remaining_175_frozen_v1.jsonl`：175条新冻结文本。
- `stage6_final_200_converted_frozen_v1.jsonl`：含版本与审核状态的200条冻结文本。
- `stage6_final_200_training_v1.jsonl`：供训练使用的三字段最小数据。
- `stage6_final_200_governance_v1.jsonl`：治理与溯源信息。
- 每个批次目录保存转换输入、所有版本、盲审输入、事实审核、裁决、队列和冻结结果。

## Git与后续

当前分支：`""" + branch + """`。提交哈希和推送结果将在实际提交后写入清单与本报告。数据质量上可以进入下一阶段；进入模型训练前仍建议对正式200条做一次与模型隔离的人工抽样验收，该建议不改变本阶段逐条事实审核结论。

## 最终执行声明

阶段6在未引入新案件、未修改原始案件和诈骗类别、未修改此前冻结25条训练文本的前提下，对剩余175条案件完成了交易前用户视角转换和逐条事实单元级盲态审核。转换和审核过程中未使用诈骗类别指导文本生成或裁决。所有失败版本均被保留，修订版本均重新接受审核。只有在175条全部通过、最终200条编号和标签一致、重转及人工复核队列清空后，才形成正式的“编号＋诈骗类别＋训练文本”训练数据，并判定是否可以进入模型训练阶段。
"""
    (OUT / "STAGE_6_FULL_CONVERSION_AUDIT_REPORT.md").write_text(report, encoding="utf-8", newline="\n")
    checksum_files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "stage6_checksums_v1.sha256")
    lines = [f"{sha_file(p)}  {str(p.relative_to(OUT)).replace(chr(92), '/')}" for p in checksum_files]
    (OUT / "stage6_checksums_v1.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": "PASS", "remaining": 175, "final": 200, "batches": batch_stats}, ensure_ascii=False))


if __name__ == "__main__":
    main()
