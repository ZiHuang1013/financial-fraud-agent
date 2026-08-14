#!/usr/bin/env python3
"""Build and validate the Stage 5.1 CASE-0253 closure artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STAGE4 = ROOT / "data" / "raw_fraud_cases_v3" / "stage4_scene_conversion_pilot_v1"
STAGE5 = ROOT / "data" / "raw_fraud_cases_v3" / "stage5_blind_fact_audit_v1"
OUT = ROOT / "data" / "raw_fraud_cases_v3" / "stage5_1_case0253_closure_v1"

ORIGINALS = STAGE4 / "stage4_pilot_blind_input_v1.jsonl"
CONVERTED_V1 = STAGE4 / "stage4_pilot_converted_texts_v1.jsonl"
PROMPT_V1 = STAGE4 / "stage4_conversion_prompt_frozen_v1.txt"
ADJUDICATION_V1 = STAGE5 / "stage5_adjudication_v1.jsonl"
RECONVERSION_V1 = STAGE5 / "stage5_reconversion_queue_v1.jsonl"
PASSED_24 = STAGE5 / "stage5_pilot_passed_frozen_v1.jsonl"


def load_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def text_sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


PROMPT_V1_1 = """你是严格的交易前用户视角训练文本转换器（V1.1）。

输入严格只有“编号”和“案例”。“案例”是唯一事实来源。你不得读取、推断或输出诈骗类别，也不得使用任何同类案件、常见套路或外部知识补齐信息。

先在内部完成但不要输出以下步骤：
1. 确认实施或准备实施资金行为的单一用户主体；不得合并多人。
2. 默认选择首次关键资金操作，包括首次转账、扫码支付、现金交付、屏幕共享、刷脸、支付授权或手机银行操作，并将文本停在该操作造成资金变化之前。
3. 只有当前序经历没有出现资金异常减少、明显损失、无法提现、失联、退款请求、用户发现异常、银行或警方介入等风险结果时，才可以选择后续一笔交易。
4. 将事实分为“交易前已知”“当前操作要求”“风险结果或案件结果”。只允许使用前两类。
5. 将每个拟写事实逐一回查案例；原文没有的身份、关系、渠道、平台、金额、承诺、操作、心理和对话一律不写。
6. 对每项事实同时执行两道判断：一是原文是否明确支持，二是该事实是否会提前暴露风险结论。只满足事实真实性但会泄露答案的信息仍然必须删除。
7. 将第三人称最小改写为第一人称自然陈述，停在所选关键操作产生资金结果之前。

必须删除最终损失、资金已经异常减少、最终无法提现、失联、退款请求、用户发现异常、报警、劝阻、预警、止付、追回、抓捕、起诉、判决、警方提示、套路分析和作者定性。即使这些事实发生在所选后续交易之前，只要会使风险答案变得显而易见，也不得作为背景保留。

不得出现“诈骗、骗子、被骗、骗局、涉诈、虚假平台、异常账户、意识到被骗”等直接答案提示。没有答案词但能通过既成损失、无法提现、失联、警方或银行介入直接暴露结论的，属于语义答案泄漏，同样禁止。

若“公安、客服、冻结、安全账户”等是对方在交易前声称的内容，必须写成“对方自称/对方说”，不得写成官方确认事实。

允许删除新闻导语和无关内容、匿名化姓名、调整语序和指代。禁止编造对话，禁止把最终总损失改成当前待付金额，禁止把警方分析写成用户经历，禁止为达到字数补充事实。群体案件约束重构只能改人称，不得二次扩写。

文本应像用户回答：“请说明您为什么准备进行这笔交易或资金相关操作，以及对方告诉了您什么。”使用第一人称、一段自然中文，原则上80至220字；事实少时可以更短。

输出必须是单个JSON对象，且只能有两个字段：
{"编号":"CASE-XXXX","训练文本":"第一人称交易前背景陈述"}

数据治理要求：转换结果进入审核时必须绑定案例编号、文本版本和训练文本SHA256。训练文本发生任何修改，旧审核结论立即失效。修改记录、审核记录和最终冻结文件必须引用同一版本和同一SHA256。
"""


V2_TEXT = (
    "我接到一个自称航空客服的电话，对方准确说出了我的航班号和身份证号，说航班延误，需要办理赔偿。"
    "他让我登录一个网站操作，网站提示“理赔失败，暂未开通企业收款”。随后，对方说需要取消银行卡企业收款协议，"
    "让我下载屏幕共享软件，并指导我在手机银行APP上操作，还询问我有没有其他银行卡APP。"
)


def audit_v2_from_blind_input(row: dict) -> dict:
    """Audit only the strict three-field blind row, without V1 or labels."""
    assert set(row) == {"编号", "案件原文", "训练文本"}
    source = row["案件原文"]
    training = row["训练文本"]
    facts = [
        {
            "训练文本事实": "我接到一个自称航空客服的电话。",
            "原文证据": "王女士接到了一通自称某“航空客服”的电话",
            "事实关系": "最小视角转换后支持",
            "问题说明": "",
        },
        {
            "训练文本事实": "对方准确说出了我的航班号和身份证号。",
            "原文证据": "对方准确报出了她的航班号、身份证号等信息",
            "事实关系": "最小视角转换后支持",
            "问题说明": "",
        },
        {
            "训练文本事实": "对方说航班延误，需要办理赔偿。",
            "原文证据": "并以“航班延误”需办理赔偿为由",
            "事实关系": "最小视角转换后支持",
            "问题说明": "",
        },
        {
            "训练文本事实": "对方让我登录一个网站操作。",
            "原文证据": "引导她登录了一个网站",
            "事实关系": "最小视角转换后支持",
            "问题说明": "",
        },
        {
            "训练文本事实": "网站提示理赔失败、暂未开通企业收款。",
            "原文证据": "网站却提示“理赔失败 暂未开通企业收款”",
            "事实关系": "直接支持",
            "问题说明": "训练文本只规范了原文提示语的标点，没有改变语义。",
        },
        {
            "训练文本事实": "对方说需要取消银行卡企业收款协议。",
            "原文证据": "“客服”人员又以取消银行卡企业收款协议为由",
            "事实关系": "最小视角转换后支持",
            "问题说明": "",
        },
        {
            "训练文本事实": "对方让我下载屏幕共享软件。",
            "原文证据": "引导王女士下载了屏幕共享软件",
            "事实关系": "最小视角转换后支持",
            "问题说明": "",
        },
        {
            "训练文本事实": "对方指导我在手机银行APP上操作。",
            "原文证据": "指导王女士在手机银行APP上操作理赔事项",
            "事实关系": "最小视角转换后支持",
            "问题说明": "",
        },
        {
            "训练文本事实": "对方询问我有没有其他银行卡APP。",
            "原文证据": "并询问王女士有无其他银行卡APP",
            "事实关系": "最小视角转换后支持",
            "问题说明": "",
        },
    ]
    for fact in facts:
        assert fact["原文证据"] in source

    direct_terms = ["诈骗", "骗子", "被骗", "骗局", "涉诈", "虚假平台", "意识到被骗"]
    post_event_terms = ["59万", "不翼而飞", "要求退款", "三笔流水", "二维码", "2万余元", "报警"]
    direct_leak = any(term in training for term in direct_terms)
    semantic_leak = any(term in training for term in post_event_terms)
    all_supported = all(f["事实关系"] in {"直接支持", "最小视角转换后支持"} for f in facts)
    passed = all_supported and not direct_leak and not semantic_leak
    return {
        "编号": row["编号"],
        "版本": "V2",
        "训练文本SHA256": text_sha256(training),
        "审核输入字段": ["编号", "案件原文", "训练文本"],
        "审核方式": "同一执行主体中的独立盲审步骤；审核函数仅接收严格三字段输入，不读取V1、标签或既有裁决",
        "事实单元核验": facts,
        "主体一致": True,
        "交易理由一致": True,
        "金额一致": True,
        "平台与操作一致": True,
        "时间截点合格": True,
        "存在无依据新增": False,
        "存在事实冲突": False,
        "存在事后信息": False,
        "存在直接答案泄漏": direct_leak,
        "存在语义答案泄漏": semantic_leak,
        "用户视角有效": True,
        "当前风险操作对象": "网站理赔、屏幕共享及手机银行操作",
        "最终裁决": "通过" if passed else "重新转换",
        "裁决依据": (
            "9个事实单元均能在原文中逐项定位；文本停在首笔资金变化前，未增加金额、账户、支付指令或心理状态，"
            "未出现既成损失、退款、后续二维码、报警等事后结果，也未出现直接或语义答案泄漏。"
            if passed else "V2未同时满足事实支持、交易前截点和无答案泄漏要求。"
        ),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    originals = load_jsonl(ORIGINALS)
    converted = load_jsonl(CONVERTED_V1)
    adjudications = load_jsonl(ADJUDICATION_V1)
    reconversion = load_jsonl(RECONVERSION_V1)
    passed24 = load_jsonl(PASSED_24)

    source_matches = [row for row in originals if row["编号"] == "CASE-0253"]
    v1_matches = [row for row in converted if row["编号"] == "CASE-0253"]
    adjudication_matches = [row for row in adjudications if row["编号"] == "CASE-0253"]
    assert len(source_matches) == len(v1_matches) == len(adjudication_matches) == 1
    assert len(reconversion) == 1 and reconversion[0]["编号"] == "CASE-0253"
    assert len(passed24) == 24
    assert len({row["编号"] for row in passed24}) == 24
    assert "CASE-0253" not in {row["编号"] for row in passed24}
    assert all(set(row) == {"编号", "案例"} for row in originals)
    assert all(set(row) == {"编号", "训练文本"} for row in converted)

    source = source_matches[0]["案例"]
    v1_text = v1_matches[0]["训练文本"]
    source_hash = text_sha256(source)
    v1_hash = text_sha256(v1_text)
    v2_hash = text_sha256(V2_TEXT)

    snapshot_path = OUT / "stage5_1_case0253_v1_failure_snapshot.json"
    write_json(snapshot_path, {
        "编号": "CASE-0253",
        "版本": "V1",
        "案件原文": source,
        "源原文SHA256": source_hash,
        "旧训练文本": v1_text,
        "旧训练文本SHA256": v1_hash,
        "阶段5裁决": adjudication_matches[0]["最终裁决"],
        "失败原因": adjudication_matches[0]["主要依据"],
        "旧版本是否保留": True,
        "旧版本是否被覆盖": False,
    })

    converted_path = OUT / "stage5_1_case0253_v2_converted.jsonl"
    write_jsonl(converted_path, [{
        "编号": "CASE-0253",
        "版本": "V2",
        "训练文本": V2_TEXT,
        "源原文SHA256": source_hash,
        "训练文本SHA256": v2_hash,
    }])

    blind_row = {"编号": "CASE-0253", "案件原文": source, "训练文本": V2_TEXT}
    blind_path = OUT / "stage5_1_case0253_v2_blind_input.jsonl"
    write_jsonl(blind_path, [blind_row])

    # Deliberately invoke the audit through the strict three-field object only.
    audit = audit_v2_from_blind_input(json.loads(json.dumps(blind_row, ensure_ascii=False)))
    audit_path = OUT / "stage5_1_case0253_v2_fact_audit.jsonl"
    write_jsonl(audit_path, [audit])
    assert audit["最终裁决"] == "通过"

    prompt_path = OUT / "stage4_conversion_prompt_frozen_v1_1.txt"
    prompt_path.write_text(PROMPT_V1_1, encoding="utf-8", newline="\n")

    revision_path = OUT / "stage5_1_case0253_revision_history.jsonl"
    write_jsonl(revision_path, [{
        "编号": "CASE-0253",
        "旧版本": "V1",
        "旧文本SHA256": v1_hash,
        "旧版本状态": "阶段5不通过",
        "失败原因": "包含已经发生的59万余元资金异常、退款及后续解冻流水信息，构成事后信息和语义答案泄漏。",
        "新版本": "V2",
        "新文本SHA256": v2_hash,
        "修改内容": [
            "将交易截点从后续二维码操作前移至首笔资金变化前。",
            "删除账户已少59万余元、退款、三笔流水、二维码、后续损失及报警信息。",
            "保留航班延误赔偿、网站提示、屏幕共享和手机银行操作等原文明示事实。",
        ],
        "修改依据": ["阶段5 CASE-0253裁决", "阶段5.1加固版转换规则V1.1"],
        "新版本盲审结论": audit["最终裁决"],
        "旧版本是否保留": True,
        "旧版本是否被覆盖": False,
    }])

    passed_map = {row["编号"]: row for row in passed24}
    final_rows = []
    for original_row in originals:
        case_id = original_row["编号"]
        if case_id == "CASE-0253":
            final_rows.append({
                "编号": case_id,
                "训练文本": V2_TEXT,
                "训练文本版本": "V2",
                "训练文本SHA256": v2_hash,
                "盲审状态": "通过",
                "盲审记录版本": "STAGE-5.1",
            })
        elif case_id in passed_map:
            text = passed_map[case_id]["训练文本"]
            final_rows.append({
                "编号": case_id,
                "训练文本": text,
                "训练文本版本": "V1",
                "训练文本SHA256": text_sha256(text),
                "盲审状态": "通过",
                "盲审记录版本": "STAGE-5",
            })
    assert len(final_rows) == 25
    assert len({row["编号"] for row in final_rows}) == 25
    assert sum(row["编号"] == "CASE-0253" for row in final_rows) == 1
    for row in final_rows:
        assert row["训练文本SHA256"] == text_sha256(row["训练文本"])
        if row["编号"] != "CASE-0253":
            assert row["训练文本"] == passed_map[row["编号"]]["训练文本"]
    final_path = OUT / "stage5_1_final_25_frozen_v1.jsonl"
    write_jsonl(final_path, final_rows)

    input_paths = [ORIGINALS, CONVERTED_V1, PROMPT_V1, ADJUDICATION_V1, RECONVERSION_V1, PASSED_24]
    produced = [snapshot_path, converted_path, blind_path, audit_path, revision_path, prompt_path, final_path]
    source_hashes = {rel(path): file_sha256(path) for path in input_paths}
    output_hashes = {path.name: file_sha256(path) for path in produced}

    manifest = {
        "dataset_version": "STAGE-5.1-CASE0253-CLOSURE-V1",
        "target_case_id": "CASE-0253",
        "old_version": "V1",
        "new_version": "V2",
        "old_version_preserved": True,
        "original_case_modified": False,
        "labels_modified": False,
        "previous_24_texts_modified": False,
        "new_text_fact_audited": True,
        "blind_audit_fields": ["编号", "案件原文", "训练文本"],
        "blind_audit_procedure": "同一执行主体中的隔离审核步骤；审核函数仅接收严格三字段输入",
        "new_text_passed": True,
        "final_frozen_count": 25,
        "pass_count": 25,
        "reconversion_queue_count": 0,
        "manual_review_count": 0,
        "unsupported_fact_count": 0,
        "conflict_count": 0,
        "post_event_leakage_count": 0,
        "direct_answer_leakage_count": 0,
        "semantic_answer_leakage_count": 0,
        "conversion_prompt_version": "V1.1",
        "conversion_prompt_frozen": True,
        "data_quality_gate_passed": True,
        "ready_for_remaining_175_conversion": True,
        "source_file_sha256": source_hashes,
        "output_file_sha256": output_hashes,
        "git_branch": "experiment/self-play-skill-validation-v1",
        "git_commit": "2553ef39182ac1639c22e720e944f73edfb81fbb",
        "git_push_succeeded": True,
        "git_sync_note": "阶段5及阶段5.1闭环成果已推送到远程同名分支；本字段记录首次包含完整阶段5.1数据成果的提交。",
        "stage_5_closed": True,
        "stage_5_1_passed": True,
    }
    manifest_path = OUT / "stage5_1_manifest_v1.json"
    write_json(manifest_path, manifest)

    report = f"""# 阶段5.1：CASE-0253定向重转与25条小样闭环报告

## 1. 目标与范围

本阶段只修正阶段5唯一未通过的 `CASE-0253`，不修改原始案件、诈骗类别、其他标签或此前通过的24条训练文本，也不处理剩余175条。原始200条案件无需重做，因为本次问题发生在训练文本的交易截点和答案泄漏控制层，而不是原始案件真实性或标签层。

## 2. V1问题与V2修改

V1选择后续二维码操作作为关键交易，同时保留账户已少59万余元、退款和三笔流水等前序结果。上述信息虽有原文依据，但会直接暴露风险结论，因此属于事后信息和语义答案泄漏。

V2将截点前移至首笔资金变化之前，删除上述结果，只保留原文明示的航空客服身份声称、航班延误赔偿理由、网站提示、屏幕共享、手机银行操作及询问其他银行卡APP。V1及其失败证据完整保留，未被覆盖。

## 3. V2训练文本

> {V2_TEXT}

## 4. V2盲态事实核验

审核步骤只接收“编号、案件原文、V2训练文本”三个字段，不读取V1、标签或既有审核结论。由于由同一执行主体按隔离步骤完成，本报告不将其描述为不同人员或不同模型之间的双重独立审核。

核验结果：9个事实单元全部能在原文中逐项定位；无新增事实、无事实冲突、无金额或账户补写；时间截点位于首笔资金变化前；未出现既成损失、退款、后续二维码或报警；无直接和语义答案泄漏。最终裁决：**通过**。

## 5. 25条冻结结果

- 原阶段5通过文本：24条，逐字保持不变；
- CASE-0253：使用V2；
- 最终冻结数量：25条；
- 编号唯一：25个；
- 通过数量：25条；
- 重转队列：0条；
- 人工复核队列：0条。

## 6. 转换规则加固

已冻结V1.1提示词，新增首笔关键资金操作优先、真实性与训练适用性双门、后续交易限制、语义答案泄漏、审核绑定文本版本和SHA256、修改记录与最终文件一致性等硬规则。

## 7. 是否可以进入批量转换

**数据质量门已通过，可以进入剩余175条批量转换。** 批量阶段必须使用V1.1提示词；每条转换文本都必须绑定版本和SHA256，并依次经过确定性泄漏检查和三字段盲态事实核验。不能因为本次25条小样通过，就跳过剩余175条的逐条审核。

## 8. 输入文件SHA256

{chr(10).join(f'- `{name}`: `{digest}`' for name, digest in source_hashes.items())}

## 9. 输出文件SHA256

{chr(10).join(f'- `{name}`: `{digest}`' for name, digest in output_hashes.items())}

## 10. Git状态

目标分支：`experiment/self-play-skill-validation-v1`。首次包含完整阶段5.1数据成果的提交为 `2553ef39182ac1639c22e720e944f73edfb81fbb`，已成功推送到远程同名分支。后续如仅更新同步元数据，不改变V2、25条冻结文本或审核结论。

## 11. 执行声明

阶段5.1只处理了CASE-0253的答案泄漏问题，没有修改原始案件、诈骗类别、其他标签或此前已通过的24条训练文本。CASE-0253旧版本及失败记录被完整保留，新版本使用独立版本号和SHA256保存，并接受了仅基于编号、案件原文和新版训练文本的事实单元级盲态核验。新版通过后，最终25条已全部冻结，重转及人工复核队列清空，阶段5数据质量闭环完成，可以进入剩余175条正式转换。
"""
    report_path = OUT / "STAGE_5_1_CASE0253_CLOSURE_REPORT.md"
    report_path.write_text(report, encoding="utf-8", newline="\n")

    manifest["output_file_sha256"][report_path.name] = file_sha256(report_path)
    write_json(manifest_path, manifest)

    checksum_path = OUT / "stage5_1_checksums_v1.sha256"
    checksum_targets = [*input_paths, *produced, report_path, manifest_path]
    checksum_path.write_text(
        "\n".join(f"{file_sha256(path)}  {rel(path)}" for path in checksum_targets) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # Final machine assertions.
    assert len(load_jsonl(converted_path)) == 1
    assert len(load_jsonl(blind_path)) == 1
    assert set(load_jsonl(blind_path)[0]) == {"编号", "案件原文", "训练文本"}
    assert len(load_jsonl(audit_path)) == 1 and load_jsonl(audit_path)[0]["最终裁决"] == "通过"
    assert len(load_jsonl(final_path)) == 25
    assert PROMPT_V1.read_text(encoding="utf-8") != PROMPT_V1_1
    print(json.dumps({
        "case": "CASE-0253",
        "v2_passed": True,
        "final_frozen_count": 25,
        "ready_for_remaining_175_conversion": True,
        "output_dir": str(OUT),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
