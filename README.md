# 青盾：面向交易前干预的自进化金融欺诈识别智能体

青盾不是简单的“诈骗问答机器人”，而是一个比赛原型：在银行交易发生前融合对话、账户、收款方和操作行为等受控模拟信号，判断风险、解释证据，并给出提醒、加强认证、暂停交易或人工复核建议。

项目的核心研究问题是：多Agent能否从当前识别Agent的真实失败中，自动发现、生成和筛选可复用Skill，同时保持诈骗召回、减少正常业务误伤，并支持审计与回滚。

> 当前状态：R3正式第一轮完成并定位两个边界错误机制；R4正式第二轮围绕这些错误定向补证，自动生成并修订 `AUTO-SK-R4-001@1.0.1`。该Skill在全新40条五模型银标holdout上修复2条、引入0条新错，准确率由92.5%升至97.5%，诈骗召回保持100%，已进入非空 `Auto-R4`。这仍是小规模受控实验，不等于最终Skill库或生产性能。

## 当前技术主线

```text
人定义银行业务赛道和安全边界
        ↓
Challenger针对当前Agent出题
        ↓
Data Judge审核题目和标签
        ↓
Reasoner使用当前Skill库答题
        ↓
双Error Judge确认真实错误
        ↓
按赛道和错误原因聚类
        ↓
Proposer与Generator自动产生候选Skill
        ↓
Critic审核＋隔离验证＋历史回放
        ↓
接受、修改、观察或拒绝
```

人工负责业务范围、事实标准、安全门槛和发布审批；只有从当前Solver真实失败中自动提取并通过验证的能力，才称为 `Auto-Evolved Skill`。

## 六个银行业务赛道

| 编号 | 赛道 | 主要风险 |
|---|---|---|
| T01 | 身份与授权 | 冒充领导、亲友、银行或客服，授权真实性 |
| T02 | 账户与凭证 | 验证码、密码、远控、屏幕共享、账户接管 |
| T03 | 支付与转账 | 陌生账户、异常收款主体、绕过审批和风控 |
| T04 | 信贷与征信 | 贷款前收费、解冻金、保证金、征信修复 |
| T05 | 投资与财富 | 虚假投资、荐股、任务返利、高收益承诺 |
| T06 | 平台与数字渠道 | 钓鱼链接、虚假App、站外付款和平台交易 |

六个赛道都会接受挑战和评估，但不会为了凑数而强制每个赛道生成Skill。每个赛道最终必须明确属于：已有有效Skill、基础模型暂时胜任、存在能力缺口或证据不足。

## 当前实验进度

| 阶段 | 定位 | 结果 |
|---|---|---|
| 3.9.0 | 冻结多Agent协议、数据空间和安全门槛 | 完成 |
| R1 / 3.9.1 | 预实验：跑通完整自进化链路 | 未接收Skill，安全回退到Base |
| R1修复 / 3.9.1.1 | 检查候选Skill边界和结构 | 保持安全空Skill状态 |
| R2 / 3.9.2 | 预实验：检验剩余错误和Skill副作用 | 候选Skill修复0条、新增9错，已拒绝 |
| 3.9.2.1 | 三角色边界复核＋成对验证集 | 9条失败中4条模型错误、5条标签错误；形成24条隔离验证题 |
| 3.9.2.2 | 校准后复算＋六赛道R3输入冻结 | `Auto-R2-Calibrated-Base`，`R3_READY` |
| R3正式第1轮 | 六赛道完整自进化闭环 | 36条双审案例、8条确认失败、2个观察簇；`Auto-R3` 安全继承 |
| R4正式第2轮 | 围绕R3错误簇定向补证和失败驱动修订 | 1个Auto Skill通过全新40条holdout；形成非空 `Auto-R4` |

### 轮次命名说明

| 名称 | 实验定位 | 输入 | 输出 |
|---|---|---|---|
| 历史R1 | 预实验与工程调试 | Base | `Auto-R1-SAFE-EMPTY` |
| 历史R2 | 预实验与边界诊断 | Auto-R1 | `Auto-R2-SAFE-INHERIT` |
| R3 / 正式第1轮 | 六赛道广泛发现 | `Auto-R2-Calibrated-Base` | `Auto-R3` |
| R4 / 正式第2轮 | 定向修复剩余错误和副作用 | `Auto-R3` | `Auto-R4` |
| R5 / 正式第3轮 | 组合压力测试与收敛 | `Auto-R4` | `Auto-R5` |
| Cross-Time Replay | 跨轮比较，不默认R5最好 | 校准起点＋R3/R4/R5 | `Auto-Best` |

R2的22条发现题在纠正5条错误标签后，三分类准确率由63.64%变为86.36%。这是评价标签得到修正，不是模型重新训练后的性能提升。

当前六赛道基线审计结论：

- T01、T03、T04、T05：已有确认的能力缺口；
- T02、T06：当前证据不足，不能提前宣称长期胜任；
- 当前正式Skill库仍为空，旧候选Skill不会自动恢复。

## 关键结果入口

- 项目主线：[`docs/PROJECT_CORE_MEMORY.md`](docs/PROJECT_CORE_MEMORY.md)
- R2客观评估：[`reports/stage_3_9_2/OBJECTIVE_RESULT_ASSESSMENT.md`](reports/stage_3_9_2/OBJECTIVE_RESULT_ASSESSMENT.md)
- 边界校准：[`reports/stage_3_9_2_1/OBJECTIVE_RESULT_ASSESSMENT.md`](reports/stage_3_9_2_1/OBJECTIVE_RESULT_ASSESSMENT.md)
- R1/R2校准后复算：[`reports/stage_3_9_2_2/R1_R2_RECOMPUTED_METRICS.md`](reports/stage_3_9_2_2/R1_R2_RECOMPUTED_METRICS.md)
- 六赛道能力地图：[`reports/stage_3_9_2_2/SIX_TRACK_BASELINE_CAPABILITY_MAP.md`](reports/stage_3_9_2_2/SIX_TRACK_BASELINE_CAPABILITY_MAP.md)
- R3输入冻结：[`reports/stage_3_9_2_2/R3_INPUT_FREEZE_REPORT.md`](reports/stage_3_9_2_2/R3_INPUT_FREEZE_REPORT.md)
- 阶段A总评：[`reports/stage_3_9_2_2/OBJECTIVE_RESULT_ASSESSMENT.md`](reports/stage_3_9_2_2/OBJECTIVE_RESULT_ASSESSMENT.md)
- 正式轮次映射：[`configs/formal_evolution/round_mapping.json`](configs/formal_evolution/round_mapping.json)
- R3启动封签：[`reports/stage_3_9_3_formal_r3_launch/R3_LAUNCH_SEAL_REPORT.md`](reports/stage_3_9_3_formal_r3_launch/R3_LAUNCH_SEAL_REPORT.md)
- R3角色协议：[`reports/stage_3_9_3_formal_r3_launch/R3_ROLE_PROTOCOL.md`](reports/stage_3_9_3_formal_r3_launch/R3_ROLE_PROTOCOL.md)
- R3就绪结论：[`reports/stage_3_9_3_formal_r3_launch/R3_READINESS.md`](reports/stage_3_9_3_formal_r3_launch/R3_READINESS.md)
- R3客观结果：[`reports/stage_3_9_3_formal_r3/OBJECTIVE_RESULT_ASSESSMENT.md`](reports/stage_3_9_3_formal_r3/OBJECTIVE_RESULT_ASSESSMENT.md)
- R3六赛道结果：[`reports/stage_3_9_3_formal_r3/SIX_TRACK_RESULT_REPORT.md`](reports/stage_3_9_3_formal_r3/SIX_TRACK_RESULT_REPORT.md)
- R4客观结果：[`reports/stage_3_9_4_formal_r4/OBJECTIVE_RESULT_ASSESSMENT.md`](reports/stage_3_9_4_formal_r4/OBJECTIVE_RESULT_ASSESSMENT.md)

## 运行Demo

环境要求：Python 3.10或更高版本。

```powershell
python app.py
```

然后打开 <http://127.0.0.1:8000>。Windows用户也可以双击 `start_demo.bat`。

不配置API Key时可以使用规则模式。若使用ChatAnywhere，请复制 `.env.example` 为 `.env` 并填写自己的密钥；`.env` 已被Git忽略，严禁提交真实密钥。

## 复现最新校准阶段

阶段3.9.2.2是确定性复算，不调用外部API：

```powershell
python tools/run_stage_3_9_2_2.py --mode dry-run
python tools/run_stage_3_9_2_2.py --mode run
python tools/validate_stage_3_9_2_2.py
```

相关3.9阶段回归测试：

```powershell
python -m pytest tests/test_stage_3_9_0_protocol.py tests/test_stage391_auto_r1.py tests/test_stage3911_r1_repair.py tests/test_stage392_auto_r2.py tests/test_stage3921_boundary_calibration.py tests/test_stage3922_calibration.py -q
```

## 下一步

R3正式第1轮完成弱点发现，R4正式第2轮通过定向补证、自动提取、失败驱动修订和全新holdout验证，产生首个通过门槛的Auto Skill。R5应以Auto-R4为输入，优先挑战该Skill的副作用、剩余诈骗漏判机制和跨赛道组合场景；之后通过Cross-Time Replay选择 `Auto-Best`，再接入Skill路由器和交易前干预App。

## 重要边界

- 项目数据包含权威案例整理、人工或多模型复核数据以及受控合成挑战题，必须区分来源和用途。
- 自博弈案例用于发现能力缺口，不能直接作为真实生产性能证明。
- 正式封存测试集在方案冻结前不得读取或用于Skill生成。
- 生成式模型不能单独执行冻结账户等高风险动作，必须结合确定性规则、可信业务信号或人工审批。
- 本项目用于比赛研究和风险提示，不构成公安、司法或银行的最终认定。

## R5 正式第三轮结果（3.9.5）

R5 已完成“Challenger 出题 → 双 Data Judge 审题 → Reasoner 对照答题 → 双 Error Judge 确认 → 错误聚类 → Proposer/Generator 自动提出 Skill → Critic 审核 → 独立校准集与留出集验证”的完整闭环。

- 36 条新压力案例全部通过双重数据审核，覆盖 6 条银行业务赛道。
- Auto-R4 相比无 Skill：准确率 83.33% → 94.29%，诈骗 F1 80.00% → 92.31%，信息不足准确率 58.33% → 91.67%。
- R5 自动产生 1 个候选 Skill；它在校准集表现很好，但在独立留出集新增 8 条诈骗漏判，因此按冻结门槛拒绝。
- Auto-R5 安全继承 Auto-R4，当前有效 Skill 为 `AUTO-SK-R4-001@1.0.1`；正式封存测试集未读取。
- 本轮估算费用 2.1954 元。下一步是 Cross-Time Replay 选择 `Auto-Best`，再进入 Skill 路由器。

详细报告：[`reports/stage_3_9_5_formal_r5/OBJECTIVE_RESULT_ASSESSMENT.md`](reports/stage_3_9_5_formal_r5/OBJECTIVE_RESULT_ASSESSMENT.md)

## Cross-Time Replay结果（3.9.6）

在111条统一Replay案例上进行了三次重复评测并逐案例多数投票。`AUTO-SK-R4-001@1.0.1` 将准确率94.59%提升至96.40%、信息不足识别78.95%提升至100%，且正常误报未增加；但诈骗召回由100%降至96.36%。因此 `Auto-Best` 默认使用校准基线，该Skill保留为3.10路由候选，禁止无条件全局加载。正式封存测试集尚未读取。

详细报告：[`reports/stage_3_9_6_cross_time_replay/OBJECTIVE_RESULT_ASSESSMENT.md`](reports/stage_3_9_6_cross_time_replay/OBJECTIVE_RESULT_ASSESSMENT.md)

## Router-Auto结果（3.10）

已实现可审计的确定性Skill路由器。在111条开发Replay上，按需加载将准确率由94.59%提升到98.20%，信息不足准确率由78.95%提升到100%，同时诈骗召回保持100%、正常误报保持2.70%。路由器仅在25条关键事实缺失案例中加载 `AUTO-SK-R4-001@1.0.1`，相对不加载版本修复4条且未引入新三分类错误。该结果仍属于开发选择；正式封存测试集尚未读取。

运行与验证：

```powershell
python tools/run_router_auto.py run
python tools/run_router_auto.py validate-only
```

详细报告：[`reports/stage_3_10_router_auto/OBJECTIVE_RESULT_ASSESSMENT.md`](reports/stage_3_10_router_auto/OBJECTIVE_RESULT_ASSESSMENT.md)

## 冻结版青盾业务沙箱（3.10.1／4.0）

Router-Auto、Auto-Skill和Agent输出协议已生成SHA-256冻结封签，并接入本地“交易前反诈业务沙箱”。平台支持8类模拟银行/终端信号，展示诈骗三分类、风险等级、证据链、追问、干预建议以及Skill路由原因。

```powershell
python app.py
```

打开 <http://127.0.0.1:8000/>。没有API Key时选择“本地演示模式”；配置API后可选择真实Agent。演示模式会明确标注，不冒充模型实验结果。

- 冻结清单：[`configs/frozen_release/router_agent_v1/freeze_manifest.json`](configs/frozen_release/router_agent_v1/freeze_manifest.json)
- 冻结报告：[`reports/stage_3_10_1_freeze/FREEZE_REPORT.md`](reports/stage_3_10_1_freeze/FREEZE_REPORT.md)
- 平台报告：[`reports/stage_4_0_sandbox/IMPLEMENTATION_REPORT.md`](reports/stage_4_0_sandbox/IMPLEMENTATION_REPORT.md)
