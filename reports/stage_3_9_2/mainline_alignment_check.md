# 3.9.2 主线对齐检查

1. 本阶段完整执行第二轮出题、审题、当前Solver答题、错误确认、聚类、自动Skill生成、审核、隔离验证、更新和回放。
2. 当前Solver是正式Auto-R1-SAFE-EMPTY，行为等同Base但版本与课程不等同Base。
3. R2读取R1的新失败课程和副作用，形成当前策略新轨迹，不重复R1广撒网。
4. 仅产生Auto-Evolved候选，不加载或改名Expert-Seed。
5. Challenger只针对R1交接中的信息不足、硬风险、正常保护、类型映射和干预缺口。
6. Skill只可从双Error Judge确认的R2失败簇自动生成。
7. 保留双Data Judge、双Error Judge、Critic、Validator和Skill Manager。
8. 发现集、隔离验证、历史回放与正式封存空间分离。
9. fraud_judgment、transaction_risk和recommended_intervention分离。
10. 单候选最多修订一次、候选最多3个、费用或安全硬门槛触发即停止。
11. 输出Auto-R2快照和R3组合压力课程。
12. 错误维度及Skill均连接交易前识别、核验、加强认证、暂停建议和人工审核。

结论：pass。
