# R3正式第1轮完整自进化执行提示词

你是一名中文金融欺诈识别算法工程师、多 Agent 自博弈系统工程师、Agent Skill 自动发现与进化工程师、金融安全评测工程师和 Python 工程师。请在本仓库完成“R3正式第1轮完整自进化”，输入 Agent 固定为 `Auto-R2-Calibrated-Base`，输出固定命名为 `Auto-R3`。

## 一、不可改变的实验协议

1. R3 是 Formal Evolution Round 1；历史 R1/R2 只作为预实验与边界校准依据。
2. 六条赛道为 T01身份与授权、T02账户与凭证、T03支付与转账、T04信贷与征信、T05投资与财富、T06平台与数字渠道。
3. 每赛道生成6条案例，必须恰好包含2条诈骗、2条正常、2条信息不足；至少2条Hard、1条多轮、1组边界对照，共36条。
4. 六赛道均须接受检验，但不得强迫每个赛道产生 Skill。赛道最终状态只能是：`skill_validated`、`baseline_currently_sufficient`、`capability_gap_confirmed`、`evidence_insufficient`。
5. 24条冻结成对验证案例禁止向 Challenger、Proposer、Generator 和 Critic 暴露，只能在候选 Skill 完成后用于隔离验证。
6. 正式测试集正文继续封存，不读取、不运行；Expert-Seed 或人工预写 Skill 不得混入 Auto Skill 成果。
7. fraud_judgment、transaction_risk、recommended_intervention 必须分开判断；信息不足可同时为高风险并建议暂停核验。
8. 候选 Skill 最多3个，每个最多修订1次；不降低门槛追求 Skill 数量，无可靠失败簇时允许零 Skill 安全继承。

## 二、必须完整执行的闭环

1. Challenger：针对六赛道和当前 Agent 的能力边界生成案例与标准 Rubric，不读取隔离验证数据。
2. Data Judge A/B：相互独立审核现实性、标签、证据、正常正证据、信息不足边界、风险、干预、隐私、重复与答案泄漏。双通过才可进入发现集；未通过案例最多修订一次并重新双审。
3. Reasoner：只使用 `Auto-R2-Calibrated-Base` 回答双审通过案例，不加载旧的被拒 Skill。
4. Error Judge A/B：相互独立排除坏题、标签争议、API故障和表达差异；只有双方均确认的真实 Solver 错误才能进入后续步骤。
5. Failure Clusterer：按“银行赛道＋底层错误机制”聚类，不能只按诈骗名称聚类。普通簇至少2条；重大资金或账户安全单例须明确说明例外。
6. Skill Proposer：仅根据确认失败和错误分析提出 add/revise/split/merge/observe/reject，不读取隔离验证题。
7. Skill Generator：仅把合格提议转换为结构化 Auto-Evolved Skill，保存案例、错误簇、模型、提示词与版本来源，不得宣称有效。
8. Skill Critic：检查过度概括、关键词过拟合、诈骗漏报、正常误伤、信息不足滥用、标签/风险/干预混淆、权限越界和重复。需要时只允许一次修订。
9. Validation Agent：逐 Skill 比较无 Skill 与加载 Skill，在冻结24条成对边界集及历史回放集上计算修复、新错、诈骗召回、正常误报、接口错误、成本和延迟。
10. Skill Manager：只有满足“至少修复1条未见案例、修复数大于新增错误、无新增明确诈骗漏报、无新增严重正常误伤、诈骗召回不下降、边界集和历史回放不显著退化”的 Skill 才可进入 Auto-R3。
11. 将接受的 Skill 组成 Auto-R3 并回放；若无 Skill 通过，仍输出名为 Auto-R3 的安全继承快照并明确其行为等价于 `Auto-R2-Calibrated-Base`，不得伪称能力提升。

## 三、输出和审计要求

必须保存：36条Challenger案例、双Data Judge记录、接收/拒绝/争议清单、Reasoner输出、双Error Judge记录、确认失败、六赛道指标、失败簇、Proposer操作、候选Skill、Critic结果、逐Skill验证、24条成对验证、历史回放、Skill Manager决定、Auto-R3快照、回滚清单、费用延迟、数据泄漏审计、六赛道结果报告和客观结果评估。

公开产物不得包含 API Key、真实个人敏感信息或私有原始接口响应；API原始缓存放入被 `.gitignore` 排除的 private 目录。遇到接口偶发错误应使用稳定任务ID恢复执行，避免重复付费；遇到难以解决但不影响主线的问题记录限制并继续，不得绕过双审、隔离或安全门槛。
