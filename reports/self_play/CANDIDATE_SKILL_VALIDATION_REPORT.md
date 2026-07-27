# 候选Skill一次性独立验收报告

- 候选：CAND-SK-003
- 数据性质：40条五模型共识银标签，不是人工金标签。
- Base准确率：0.925
- Candidate准确率：0.85
- fraud F1变化：-0.0314
- 正常误报变化：0
- 改善：['CN-N0046']
- 回退：['CN-F0077', 'CN-F0083', 'CN-F0088', 'CN-N0047']
- 结论：revise_for_next_round

候选未被accepted；validation不会在本轮再次访问或用于调Skill。