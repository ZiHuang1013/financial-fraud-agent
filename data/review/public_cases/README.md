# 公开案例数据规范

本目录包含50条公开诈骗案例的人工评审材料。当前目标是先建立可信、可追溯的轻量知识数据，用于RAG；以后再按需求补充字段或生成关系图。

## 基本原则

1. 原始来源长期保留，结构化结果按需求逐步提取。
2. 原始来源不因Schema升级而重写；标签和提取结果允许纠错、补充和升级。
3. 知识数据与对抗训练数据分开。知识可以派生训练题，合成训练题不能反向成为真实知识。
4. 只记录来源支持的中性事实；未知信息不得由AI补造。
5. 只有人工审批通过的数据才能进入正式知识库和RAG。

## 文件分工

每条案例当前对应两类文件：

- `cases/Cxxx.md`：供人审批，保存来源、必要原文摘录、改写内容、评分和审批意见。
- `structured/Cxxx.json`：供程序使用，保存当前版本需要的结构化知识。

Markdown是来源与审批依据，JSON是可重新生成、可升级的派生数据。两者通过`case_id`关联。

团队已有的`data/reviewed/accepted_cases.jsonl`服务于对抗训练和评测，包含题面、答案、难度、数据切分和生成约束，不是本目录的知识库输入。团队的`fact_skeletons.jsonl`可以提供字段参考，但不直接替代这里的人工审批知识记录。

## 来源保存要求

每条案例必须在Markdown中记录：

- 来源标题、发布机构和原始链接；
- 发布日期和本次访问日期；
- 支持本案例的必要原文摘录；
- 来源等级和核验结果；
- 对原文做过哪些脱敏、删减或场景化改写。

能够合法保存原文快照时，可记录快照路径和内容哈希；不能保存全文时，至少保留必要摘录、链接和访问日期。只保存链接不够，因为网页可能删除或修改。

原始来源原则上不修改。需要修正标题、链接或摘录时，在审批记录中说明原因。旧的结构化标签不是永久结论，发现错误后可以修正，但不得静默覆盖已经发布的知识版本。

## knowledge_case_v1

V1只提取当前RAG、风险识别和人工审批需要的信息。

必填字段：

- `schema_version`：固定为`knowledge_case_v1`；
- `case_id`：稳定且唯一；
- `scenario_name`：方便人阅读的中文案例名；
- `case_summary`：不泄漏事后答案的中性摘要；
- `fraud_type`：统一主类型；
- `marketing_hooks`：吸引用户或建立信任的方式；
- `claimed_purposes`：对方声称资金或操作的用途；
- `requested_actions`：要求用户执行的动作；
- `risk_signals`：可跨案例复用的异常行为；
- `missing_information`：仍需核验的信息；
- `interventions`：建议采取的干预；
- `information_boundary`：事前可用信息与事后信息的边界；
- `review_status`：审批状态。

当前确有信息时再填写的可选字段：

- `secondary_types`；
- `payment_methods`；
- `contact_channels`；
- `follow_up_questions`；
- `evidence`。

```json
{
  "schema_version": "knowledge_case_v1",
  "case_id": "C001",
  "scenario_name": "虚假投资理财",
  "case_summary": "对方以投资指导为由，要求用户下载指定平台并充值。",
  "fraud_type": "fake_investment",
  "marketing_hooks": ["high_return_promise", "expert_authority"],
  "claimed_purposes": ["investment"],
  "requested_actions": ["install_unknown_app", "recharge_platform"],
  "risk_signals": ["unverifiable_platform", "designated_payment_channel"],
  "missing_information": ["平台资质", "实际收款主体"],
  "interventions": ["暂停充值", "核验平台和收款主体"],
  "information_boundary": {
    "bank_directly_available": [],
    "user_provided": ["对方自称投资导师", "对方要求下载指定平台"],
    "post_event_only": ["平台实际控制人", "最终受害人数", "判决结果"]
  },
  "review_status": "pending"
}
```

## 标签规则

`fraud_type`使用团队已有的稳定主类型：

- `fake_investment`
- `task_rebate`
- `impersonated_customer_service`
- `impersonated_law_enforcement`
- `impersonated_acquaintance_or_leader`
- `loan_or_credit`
- `phishing_or_account_takeover`
- `ticket_game_virtual_goods`
- `romance_or_trust_fraud`
- `ai_impersonation`
- `other_fraud`

具体产品、人物称呼和工具不是主类型。例如“伦敦金”“指导老师”“FaceTime”和“GOIP”应分别放入场景、话术、渠道或证据。

机器标签统一使用小写英文和下划线。同义表达只能对应一个正式标签，例如“稳赚”“保本高收益”和“保证收益”统一为`high_return_promise`。单条案例不得自行创造正式标签；无法归类时保留原始表达并提交人工审批。

`normal`和`insufficient`是训练或评测结论，不是公开诈骗知识的主类型。

## 信息边界

审批必须站在交易发生前：

- `bank_directly_available`：当前银行系统依法、实际能够取得的信息；
- `user_provided`：银行询问后由用户描述或提交的信息；
- `post_event_only`：侦查、起诉、判决或损失发生后才能确认的信息。

当前V1程序实际只有用户描述`text`和模拟金额`amount`，没有接入真实账户、历史交易、设备、IP、位置、外部风险名单或聊天记录。事后事实可以用于核对标签，但不能写进智能体的事前判断输入。

## 审批和发布

JSON只使用四种状态：

- `pending`：待审批；
- `approved`：人工通过，可以发布；
- `disputed`：存疑，等待复核；
- `rejected`：退回，不得使用。

Markdown中的“预通过-待抽检”仍对应`pending`，不等于人工通过。只有`approved`记录可以合并进正式知识JSONL并建立RAG索引。

审批顺序：

```text
核对来源
→ 区分原文事实、改写和推断
→ 检查信息边界
→ 检查主类型和行为标签
→ 检查缺失信息与干预建议
→ 评分并填写审批意见
→ 更新review_status
```

## 质量评分

每个维度0～2分，总分10分：

- 来源可核验性；
- 事实忠实度；
- 逻辑合理性；
- 标签准确性；
- 工行适配性。

10分只表示“预通过-待抽检”；9分继续人工审批；6～8分修改或复审；0～5分原则上退回。

出现以下任一问题时，无论总分多少都不能通过：来源伪造或无关、未脱敏个人信息、改写与原文冲突、把银行不可见信息写成实时输入、把合成或训练数据冒充真实知识。

来源等级仅表示出处权威性：`S`为中央司法机关或国家部委，`A`为地方司法或政府机关，`B`为可追溯一手来源的正规媒体，`C`为自媒体或无法独立核验的二手材料。来源等级不能替代案例质量评分。

## 版本迭代

### V1：轻量知识数据

适用阶段：当前50条公开案例。

要求：保存来源和必要摘录；填写V1必填字段；人工审批；只把`approved`记录用于RAG。暂不建设Neo4j，不提取账户、设备、IP和复杂实体关系。

完成标志：C001至C005验证通过，字段没有明显缺口；随后再处理剩余案例并冻结`knowledge_case_v1`。

### V1.1：规模化治理

适用阶段：案例持续增加或多人同时维护。

要求：把公开案例正式接入团队现有`source_registry`，建立正式标签字典和JSON Schema；增加自动字段校验、重复检测、来源失效检查和版本迁移脚本。V1数据继续有效，只补充可选字段和来源ID。

升级限制：V1.1只能新增可选字段或新增已审批标签，不能改变旧字段含义。

### V1.5：正式RAG

适用阶段：审批数据达到可评测规模，智能体开始稳定调用知识库。

要求：生成正式知识JSONL；定义切片和索引规则；记录检索命中的`case_id`；建立RAG评测集，分别检查检索召回、回答忠实度和引用正确性。

完成标志：可以说明智能体引用了哪条知识，更新单条案例后可以重新索引，不需要重新训练模型。

### V2：关系数据与Graph RAG

适用阶段：出现明确的多跳关系需求，或接入经授权的账户、设备、平台、域名和资金链路数据。

要求：新增稳定实体ID、关系类型、时间信息、事实级证据和权限控制；提供V1到V2迁移程序。V2建立在已审批知识之上，不从合成训练题生成真实关系。

没有多跳查询和实体关联需求时，不进入V2。

## 迭代规则

新增需求时先回到原始来源，再补充结构化字段。旧来源、`case_id`和已核验事实继续沿用；旧标签或旧提取结果发现错误时必须修正，并通过Git记录变化。

版本升级遵循：

```text
新增可选字段 → 升级小版本
修改字段含义或必填结构 → 升级大版本并迁移
新增标签 → 先评审字典，再修改数据
修改已发布知识 → 重新人工审批和建立索引
```

## 案例入口

- C001–C010：[C001](cases/C001.md) · [C002](cases/C002.md) · [C003](cases/C003.md) · [C004](cases/C004.md) · [C005](cases/C005.md) · [C006](cases/C006.md) · [C007](cases/C007.md) · [C008](cases/C008.md) · [C009](cases/C009.md) · [C010](cases/C010.md)
- C011–C020：[C011](cases/C011.md) · [C012](cases/C012.md) · [C013](cases/C013.md) · [C014](cases/C014.md) · [C015](cases/C015.md) · [C016](cases/C016.md) · [C017](cases/C017.md) · [C018](cases/C018.md) · [C019](cases/C019.md) · [C020](cases/C020.md)
- C021–C030：[C021](cases/C021.md) · [C022](cases/C022.md) · [C023](cases/C023.md) · [C024](cases/C024.md) · [C025](cases/C025.md) · [C026](cases/C026.md) · [C027](cases/C027.md) · [C028](cases/C028.md) · [C029](cases/C029.md) · [C030](cases/C030.md)
- C031–C040：[C031](cases/C031.md) · [C032](cases/C032.md) · [C033](cases/C033.md) · [C034](cases/C034.md) · [C035](cases/C035.md) · [C036](cases/C036.md) · [C037](cases/C037.md) · [C038](cases/C038.md) · [C039](cases/C039.md) · [C040](cases/C040.md)
- C041–C050：[C041](cases/C041.md) · [C042](cases/C042.md) · [C043](cases/C043.md) · [C044](cases/C044.md) · [C045](cases/C045.md) · [C046](cases/C046.md) · [C047](cases/C047.md) · [C048](cases/C048.md) · [C049](cases/C049.md) · [C050](cases/C050.md)

当前`structured/C001.json`和`structured/C001.fact.json`是过渡草稿。规范确认后，先把C001合并为一个`knowledge_case_v1`文件，再用C002至C005验证标准。
