# 数据说明

- `sample_cases.jsonl` 只用于演示程序结构，不代表真实统计分布。
- 正式数据必须记录来源、授权、脱敏方式、标注人和数据划分。
- 推荐字段：`case_id`、`text`、`label`、`fraud_type`、`risk_signals`、`intervention`、`source`、`split`。
- `train/knowledge`、`evolution`、`validation`、`test` 必须分开，固定测试集不得被技能更新器读取。

