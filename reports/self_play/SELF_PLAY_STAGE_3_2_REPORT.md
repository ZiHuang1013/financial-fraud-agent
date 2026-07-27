# 阶段3.2：正式自博弈与候选Skill验证报告

## 结论

阶段3.2工程闭环已完成。实验使用模型自生成案例和五模型共识银标签validation，不是人工金标准，也不是正式业务性能测试。test正文始终封存，未运行、未调参。

本轮确认7个双Judge一致的Solver错误，提取1个多案例候选Skill。候选在自生成开发题上修复来源失败2/2并通过开发门禁，但在一次性validation上明显回退，最终结论为**revise_for_next_round**，没有接纳为正式Skill。

## 1. 题目与数据

- 任务蓝图40个；生成有效题40道；本地拒绝0道。
- 标签：{'fraud': 16, 'normal': 13, 'insufficient': 11}；难度：{'easy': 16, 'hard': 13, 'standard': 11}。
- 弱点分布：{'insufficient_boundary': 8, 'customer_service_boundary': 7, 'sk002_boundary': 7, 'multi_turn_progressive': 7, 'investment_ticket_virtual': 5, 'normal_easy_probe': 6}。
- Corruptor共8题：7道外部坏题被Judge拒绝，1道PII-like题在外部API前本地拦截。
- development仅用于生成去重；validation在候选冻结和开发门禁通过后只访问1次；test只使用既有哈希清单，未读取正文。

## 2. Solver与Judge

- Solver-Base经Primary Judge判对31/40。
- Base结构错误1；SK002结构错误0；Candidate开发运行结构错误2。
- SK002加载7题：['SP32-TASK-0016', 'SP32-TASK-0017', 'SP32-TASK-0018', 'SP32-TASK-0019', 'SP32-TASK-0020', 'SP32-TASK-0021', 'SP32-TASK-0022']。
- 修正枚举后，SK002能把SP32-TASK-0017从Base的fraud修正为normal；其余题主要标签稳定，但这只是自生成题现象。
- Primary Judge有效记录47；Secondary独立复核23；Judge分歧1。
- 双Judge确认失败7，错误分布{'false_positive': 7}。
- 形成5个失败聚类，其中两个聚类达到至少2个独立案例门槛。

## 3. 候选Skill

- 生成并保留：CAND-SK-003（营销式贷款或理财接触的证据阈值控制）。
- 来源案例：['SP32-TASK-0037', 'SP32-TASK-0040']；状态始终为candidate。
- Skill Extractor另外给出的两个单案例草案因错误标成multi_case，被Schema拒绝。
- 开发门禁：修复2/2来源失败，正常误报1题，初步达到门禁。
- 未修改SK002 v1/v2；候选未写入accepted目录，也没有自动接纳。

## 4. 一次性validation结果

- validation访问次数：1；实际执行完成：True；共40条五模型共识银标签。
- Base：准确率0.925，fraud F1 0.9545，正常误报1，Schema错误1。
- Candidate：准确率0.85，fraud F1 0.9231，正常误报1，Schema错误2。
- 差值：准确率-0.075，fraud F1 -0.0314，正常误报变化0。
- 改善1题，回退4题；最终决定：revise_for_next_round。
- validation结果没有反馈给Challenger或Skill Extractor，也没有用于本轮修改Skill。

## 5. API、费用与稳定性

- 累计真实API调用274次，其中接口/解析调用失败4次。
- 输入Token 282222，输出Token 226693，估算累计费用2.60246元。
- 平均延迟17.0秒，P95 24.8秒。
- 累计调用包含开发中为修正Judge Schema、SK002枚举和Candidate枚举所做的真实复跑；成功请求均按包含模型、提示词和payload的request_id缓存。

## 6. 专业判断与下一步

候选Skill在自生成题上看起来有效，却在独立银标签validation上回退，说明它可能过度学习了Challenger的表达方式，或者适用范围过宽。现阶段不能进入正式技能库，更不能以此开始LoRA。
阶段3.3应围绕该Skill的4个回退案例重新分析适用边界，但不能重复使用本轮validation调参；应另建开发反例或由组员人工复核，再产生0.2.0候选。正式test继续封存。