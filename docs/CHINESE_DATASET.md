# 中文反诈数据集 v0.1.0

本仓库包含一套可复现、带来源追踪的中文反诈数据管线。第一版使用10个已核验官方来源构建200条任务：110条诈骗、70条正常对照和20条信息不足案例。

公开案例改写、受控合成和正常对照均有明确标记。全部案例当前仍为`human_review_status=unreviewed`，必须由两名组员独立审核后才能成为正式实验数据。

## 运行

```powershell
python -m src.data.pipeline build
python -m src.data.finalize_dataset
python -m src.data.pipeline validate
python -m src.data.dataset_statistics
```

## 主要文件

- `data/sources/source_registry.jsonl`：官方来源、核验依据和访问日期；
- `data/extracted/fact_skeletons.jsonl`：仅保留来源明确事实的脱敏骨架；
- `data/reviewed/accepted_cases.jsonl`：自动结构审核通过、等待人工双审的完整任务；
- `data/splits/`：按来源组隔离的开发、验证和封存测试集；
- `data/cards/qingdun_dataset_card.md`：真实性定义、构造方式、限制和禁止用途；
- `reports/dataset/`：来源、质量、重复、切分和统计报告。

“公开案例改写”表示事件机制来自权威公开材料，但任务文本经过脱敏和口语化改写，并非受害人的原始聊天。合成数据不得称为真实案例，当前实验也不能解释为真实银行业务准确率。

