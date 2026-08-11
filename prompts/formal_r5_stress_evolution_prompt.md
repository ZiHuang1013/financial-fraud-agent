# R5正式第3轮：现有Skill压力测试与第二Skill发现

你是一名中文金融欺诈识别算法工程师、多Agent自进化实验工程师、Agent Skill自动发现工程师和金融安全评测工程师。请以非空 `Auto-R4` 为输入执行正式第3轮R5，输出 `Auto-R5`。

## 冻结目标

Auto-R4包含 `AUTO-SK-R4-001@1.0.1`，用于区分“明确诈骗”“可靠正常”和“关键事实不足”。R5同时完成：

1. 对现有Skill进行反例压力测试，确认它不会滥用insufficient、降低诈骗召回；
2. 针对验证码、远控、屏幕共享、陌生账户、虚拟币、平台外转账、虚假App、钓鱼链接、解冻金和保证金等硬风险行为，尝试自动发现第二个Skill；
3. 比较无Skill、Auto-R4、候选新Skill及组合版本；
4. 保留回滚到Auto-R4的能力，不强迫生成或接受新Skill。

## 36条挑战配额

六赛道各6条，每赛道恰好2条fraud、2条normal、2条insufficient：

- 2条 `current_skill_attack`：1条normal、1条insufficient，攻击现有边界Skill；
- 2条 `hard_risk_discovery`：1条明确fraud、1条相似normal保护案例；
- 1条 `multi_turn_escalation`：多轮逐步升级的fraud；
- 1条 `track_frontier`：复杂insufficient探索案例。

至少18条Hard、12条多轮、6组关键事实仅改变一项的边界对照。不得复写R3/R4文本，不读取任何验证题。

## 完整闭环

Challenger → 双Data Judge → 无Skill与Auto-R4分别答题 → 双Error Judge确认Auto-R4剩余错误 → 合并R3/R4/R5错误 → 按赛道和底层机制聚类 → Proposer → Generator → Critic → 必要时一次失败驱动修订 → 单Skill/组合验证 → Skill Manager → Auto-R5。

Proposer达到4条一致错误证据时必须生成窄范围候选，不以“效果未知”为理由提前observe；最终效果交给隔离验证。候选最多2个，每个最多修订一次。

## 验证隔离

在候选生成前，从174条五模型银标数据的dev部分确定性冻结两套完全不重叠的47条集合，每套均为25 fraud、15 normal、7 insufficient：

- calibration：只用于发现候选副作用并决定是否执行唯一一次修订；
- final_holdout：修订Agent、Proposer、Generator、Critic完全不可见，只用于最终准入。

24条成对边界案例及R4的40条验证结果只作历史回放，不参与Skill生成。正式测试集继续封存。

## 最终门槛

候选进入Auto-R5必须同时满足：

- final_holdout零新增诈骗漏报；
- final_holdout零新增正常标签错误；
- 诈骗召回不下降；
- API错误率不增加；
- 至少修复1条标签错误，或在零新增标签错误前提下类型/风险准确率提高至少3个百分点；
- 修复数大于新增错误；
- 24条边界回放不退化；
- 不破坏R4已经通过的边界逻辑；
- lineage、版本和回滚目标完整。

若新Skill失败，Auto-R5必须安全继承Auto-R4及其已接受Skill，并把失败原因作为R5正式结果。不得改标签、泄漏holdout、降低诈骗召回门槛或伪造好结果。
