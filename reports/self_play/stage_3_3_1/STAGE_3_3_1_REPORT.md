# 阶段3.3.1：结构化输出稳定性与补充验收

## 结论

阶段3.3唯一失败是API读取超时，不是模型分类或JSON字段错误。Skill文件没有修改，最终决定为 **revise_for_next_round**。

## 工程修复

增加集中Schema、安全归一化、乱码警告、核心字段冲突拒绝、单实例锁和唯一request_id费用汇总。可自动修复字符串数组、数值字符串和等价枚举；缺核心字段、标签冲突和不可确定语义不能猜测。

## 开发复算

- 离线复用：108条；离线重解析：107条。
- 新API调用：0次；格式修复调用：0次。
- Base：{'count': 36, 'accuracy': 0.9167, 'fraud_precision': 1.0, 'fraud_recall': 1.0, 'fraud_f1': 1.0, 'normal_false_positives': 0, 'fraud_false_negatives': 0, 'insufficient_accuracy': 0.75, 'type_accuracy': 0.8333, 'risk_accuracy': 0.5556, 'schema_errors': 0, 'schema_error_rate': 0.0}。
- 0.2.0：{'count': 36, 'accuracy': 0.9722, 'fraud_precision': 1.0, 'fraud_recall': 1.0, 'fraud_f1': 1.0, 'normal_false_positives': 0, 'fraud_false_negatives': 0, 'insufficient_accuracy': 1.0, 'type_accuracy': 0.8889, 'risk_accuracy': 0.7222, 'schema_errors': 0, 'schema_error_rate': 0.0}。
- 配对：{'unchanged_correct': 32, 'improved': 3, 'regressed': 1}；门禁：True。

## Shadow Holdout

旧holdout没有任何HOLD API请求。补充验收：{"holdout_accessed": true, "access_count": 1, "base": {"count": 24, "accuracy": 0.8333, "fraud_precision": 1.0, "fraud_recall": 1.0, "fraud_f1": 1.0, "normal_false_positives": 0, "fraud_false_negatives": 0, "insufficient_accuracy": 0.5, "type_accuracy": 0.7917, "risk_accuracy": 0.625, "schema_errors": 0, "schema_error_rate": 0.0}, "candidate": {"count": 24, "accuracy": 0.8333, "fraud_precision": 1.0, "fraud_recall": 1.0, "fraud_f1": 1.0, "normal_false_positives": 0, "fraud_false_negatives": 0, "insufficient_accuracy": 0.875, "type_accuracy": 0.75, "risk_accuracy": 0.625, "schema_errors": 1, "schema_error_rate": 0.0417}, "paired": {"unchanged_correct": 17, "regressed": 3, "improved": 3, "unchanged_wrong": 1}, "passed": false}。

## 边界

旧validation没有重跑，正式test正文没有访问；本轮仍是受控合成实验，不能宣称真实业务性能。
