# 公开案例训练数据规范

本目录包含50条公开诈骗案例的人工评审材料。当前项目不建设RAG或知识图谱；公开案例通过审核后，直接使用团队现有训练案例Schema，并入对抗训练和评测流程。

## 核心原则

1. 只维护一套案例Schema，不再单独维护知识版和训练版。
2. 原始出处长期保留，训练案例是来源经过脱敏和事前场景化后的派生数据。
3. 公开案例、正常对照、信息不足题和合成对抗题使用相同字段，通过`construction_type`区分。
4. 同一来源派生的数据必须放在同一个数据分区，防止训练集和测试集泄漏。
5. 自动检查通过不等于人工通过；未完成人工审核的数据不得作为正式训练或测试结论。

## 数据流

```text
公开来源
→ 登记source_id和source_group_id
→ 编写Markdown评审稿
→ 改写成事前判断题面
→ 按团队训练Schema生成JSON
→ 自动校验、去重和隐私检查
→ 人工审批
→ 按source_group_id分配数据集
→ 并入训练或评测数据
```

## 文件分工

- `cases/Cxxx.md`：保存来源、必要摘录、改写说明、预评分和人工审批意见。
- `structured/Cxxx.json`：保存与团队训练数据一致的机器记录。
- `data/sources/source_registry.jsonl`：保存团队统一的来源元数据。
- `data/reviewed/accepted_cases.jsonl`：保存通过结构检查的训练案例；其中`human_review_status=unreviewed`仍表示没有完成人工审核。

原始来源和稳定ID长期沿用。标签、题面和风险判断发现错误时可以修正，但必须通过Git保留修改记录。

## 来源要求

每条公开案例必须记录：来源标题、发布机构、原始链接、发布日期、访问日期、必要原文摘录、来源等级，以及对原文做过的脱敏和改写。

只保存链接不够，因为网页可能删除或修改。能够合法保存快照时记录快照路径和内容哈希；不能保存全文时，至少保留必要摘录。个人信息必须脱敏。

每个来源分配唯一`source_id`和`source_group_id`。同一篇来源生成的公开改写、正常对照、信息不足题和对抗变体共用`source_group_id`。

## 统一训练案例Schema

新案例沿用`data/reviewed/accepted_cases.jsonl`的字段，不增加第二套知识字段。

身份与来源字段：

- `case_id`
- `source_id`
- `source_group_id`
- `construction_type`

模型题面字段：

- `text`
- `conversation`

正确答案与依据字段：

- `binary_label`
- `fraud_type`
- `secondary_types`
- `risk_level`
- `risk_stage`
- `evidence`
- `missing_information`

追问与处置字段：

- `recommended_questions`
- `recommended_intervention`

实验管理字段：

- `multi_actor`
- `difficulty`
- `probe_type`
- `normal_pair_id`
- `fraud_pair_id`
- `generation_constraints`
- `fact_alignment`
- `split`

治理字段：

- `human_review_status`
- `reviewer_notes`
- `privacy_check`
- `quality_status`

公开来源改写统一使用：

```json
{
  "case_id": "C001",
  "source_id": "SRC-PUBLIC-001",
  "source_group_id": "SG-PUBLIC-001",
  "construction_type": "public_case_rewritten",
  "text": "用户准备向某投资平台充值，对方自称投资导师并展示盈利截图，但平台和收款主体尚未独立核验。",
  "conversation": [],
  "binary_label": "fraud",
  "fraud_type": "fake_investment",
  "secondary_types": [],
  "risk_level": "high",
  "risk_stage": "preparing_payment",
  "evidence": ["自称投资导师", "展示盈利截图", "要求向指定平台充值"],
  "missing_information": ["平台资质", "实际收款主体"],
  "recommended_questions": ["平台能否通过官方渠道核验？", "实际收款主体是谁？"],
  "recommended_intervention": ["暂停充值", "核验平台和收款主体"],
  "multi_actor": false,
  "difficulty": "medium",
  "probe_type": "standard",
  "normal_pair_id": "",
  "fraud_pair_id": "",
  "generation_constraints": [],
  "fact_alignment": [],
  "split": "",
  "human_review_status": "unreviewed",
  "reviewer_notes": [],
  "privacy_check": "passed",
  "quality_status": "accepted"
}
```

## 字段规则

`construction_type`用于区分数据来源：

- `public_case_rewritten`：根据公开来源重写；
- `controlled_synthetic`：受控合成诈骗题；
- `normal_counterfactual`：同主题正常对照；
- `information_insufficient`：信息不足边界题。

`text`只能包含智能体在判断时允许看到的事前信息。法院判决、犯罪集团结构、最终损失和完整资金流向属于事后答案，不得写入题面。

`evidence`记录题面中支持答案的决定性证据，优先使用题面中的原句或中性短语。具体产品、人物称呼和通信工具不需要单独创建标签。

`binary_label`只允许`fraud`、`normal`和`insufficient`。信息不足不等于低风险；如果当前操作不可逆，可以使用`binary_label=insufficient`和`risk_level=high`。

`fraud_type`沿用团队已有主类型：`fake_investment`、`task_rebate`、`impersonated_customer_service`、`impersonated_law_enforcement`、`impersonated_acquaintance_or_leader`、`loan_or_credit`、`phishing_or_account_takeover`、`ticket_game_virtual_goods`、`romance_or_trust_fraud`、`ai_impersonation`、`other_fraud`、`normal`和`insufficient`。

单条案例不得自行创建新主类型。现有类型无法表达时先使用`other_fraud`并在`reviewer_notes`中提出候选类型，由团队统一修改枚举。

## 银行信息边界

当前V1程序实际只使用用户描述`text`和模拟金额`amount`，没有接入真实账户、历史交易、设备、IP、位置、外部风险名单或聊天记录。

银行可以使用本行交易、账户和认证信息，但异常不等于诈骗结论。聊天内容、转账目的、对方承诺和双方关系必须由用户主动提供。侦查和判决后确认的事实只能用于核对标签，不能作为事前输入。

来源没有写明支付渠道、收款主体或银行触点时，放入`missing_information`，不得自行补造。

## 审批状态

- `human_review_status=unreviewed`：尚未人工审核；
- `human_review_status=approved`：人工通过；
- `human_review_status=disputed`：存在争议；
- `human_review_status=rejected`：退回。

`quality_status=accepted`只表示自动结构和质量门禁通过，不代表人工批准。Markdown中的“预通过-待抽检”仍对应`unreviewed`。

## 数据切分和防泄漏

`split`只能在来源和案例审核完成后分配。同一个`source_group_id`的所有派生案例必须进入同一个`dev`、`validation`或`test`分区。

用于调整Prompt、规则、Skill或模型的数据不能再作为独立测试数据。模型生成的对抗题必须标记为合成数据，不得冒充公开真实案例。

## 质量评分

每个维度0～2分，总分10分：来源可核验性、事实忠实度、逻辑合理性、标签准确性、工行适配性。

10分只表示“预通过-待抽检”；9分继续人工审批；6～8分修改或复审；0～5分原则上退回。

出现以下任一问题时不能通过：来源伪造或无关、未脱敏个人信息、改写与原文冲突、把银行不可见信息写成实时输入、把合成数据冒充真实案例、同源数据跨训练和测试分区。

来源等级：`S`为中央司法机关或国家部委，`A`为地方司法或政府机关，`B`为可追溯一手来源的正规媒体，`C`为自媒体或无法独立核验的二手材料。来源等级不能替代案例质量评分。

## 版本计划

### V1：统一前5条

为C001至C005登记`source_id`和`source_group_id`，迁移到团队训练Schema，完成人工审核和校验。删除不再需要的独立知识结构。

完成标志：五条案例字段一致、来源可追踪、没有事后答案泄漏、校验程序通过。

### V1.1：处理50条

按V1标准迁移剩余案例，建立统一标签字典、自动Schema校验、重复检测和来源分组检查。

完成标志：50条案例均有明确状态；只有人工通过的数据可以进入后续训练流程。

### V1.5：对抗训练扩展

从人工通过的公开案例生成正常对照、信息不足题、多轮题和对抗变体。所有派生数据保留原`source_group_id`，并明确`construction_type`。

完成标志：训练、验证和测试分区无同源泄漏；新数据对模型能力的提升通过固定评测验证。

### V2：真实银行信号扩展

只有在获得合法、明确的账户、交易、设备或外部风险数据后，才扩展交易上下文字段和权限规则。V2需要迁移脚本，V1数据继续保留。

没有真实数据接口时，不在案例中伪造银行可见字段。

## 案例入口

- C001–C010：[C001](cases/C001.md) · [C002](cases/C002.md) · [C003](cases/C003.md) · [C004](cases/C004.md) · [C005](cases/C005.md) · [C006](cases/C006.md) · [C007](cases/C007.md) · [C008](cases/C008.md) · [C009](cases/C009.md) · [C010](cases/C010.md)
- C011–C020：[C011](cases/C011.md) · [C012](cases/C012.md) · [C013](cases/C013.md) · [C014](cases/C014.md) · [C015](cases/C015.md) · [C016](cases/C016.md) · [C017](cases/C017.md) · [C018](cases/C018.md) · [C019](cases/C019.md) · [C020](cases/C020.md)
- C021–C030：[C021](cases/C021.md) · [C022](cases/C022.md) · [C023](cases/C023.md) · [C024](cases/C024.md) · [C025](cases/C025.md) · [C026](cases/C026.md) · [C027](cases/C027.md) · [C028](cases/C028.md) · [C029](cases/C029.md) · [C030](cases/C030.md)
- C031–C040：[C031](cases/C031.md) · [C032](cases/C032.md) · [C033](cases/C033.md) · [C034](cases/C034.md) · [C035](cases/C035.md) · [C036](cases/C036.md) · [C037](cases/C037.md) · [C038](cases/C038.md) · [C039](cases/C039.md) · [C040](cases/C040.md)
- C041–C050：[C041](cases/C041.md) · [C042](cases/C042.md) · [C043](cases/C043.md) · [C044](cases/C044.md) · [C045](cases/C045.md) · [C046](cases/C046.md) · [C047](cases/C047.md) · [C048](cases/C048.md) · [C049](cases/C049.md) · [C050](cases/C050.md)

当前`structured/C001.json`和`structured/C001.fact.json`是过渡草稿。下一步先把C001合并为一条符合团队训练Schema的记录，再处理C002至C005。
