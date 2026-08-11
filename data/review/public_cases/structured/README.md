# 公开案例结构化草稿

这里保存人工审批阶段的机器可读草稿，不是正式训练集或测试集。

C001目前拆成两份数据：

- `C001.json`沿用团队现有案例字段，用于风险识别、追问和干预评测。
- `C001.fact.json`沿用`data/extracted/fact_skeletons.jsonl`的字段，用于后续构建知识图谱。

诈骗类型继续使用团队已有枚举`fake_investment`，风险阶段使用`preparing_payment`。表面词保留在`evidence`和事实骨架中，不再创建另一套行为标签体系。

两份数据都处于`draft`或`pending_human_review`状态。人工审批通过后，案例记录才可以迁移到正式案例JSONL，事实骨架才可以合并到知识提取数据。官方来源和审批理由保存在相邻的`cases/C001.md`，通过`case_id`关联。
