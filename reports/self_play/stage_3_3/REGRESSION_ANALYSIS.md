# 阶段3.3：3.2回退案例冻结复盘

只分析已保存结果；没有重新运行旧validation。

## CN-F0077

- 预期fraud；Base为fraud；候选为None。
- 类别：engineering_error。原因：API连接失败，不能归因Skill。

## CN-F0083

- 预期fraud；Base为fraud；候选为insufficient。
- 类别：false_negative。原因：0.1.0把尚未转账或材料不完整放在强风险/官方核验证据之前。

## CN-F0088

- 预期fraud；Base为fraud；候选为insufficient。
- 类别：false_negative。原因：0.1.0把尚未转账或材料不完整放在强风险/官方核验证据之前。

## CN-N0047

- 预期normal；Base为normal；候选为insufficient。
- 类别：normal_to_insufficient。原因：0.1.0把尚未转账或材料不完整放在强风险/官方核验证据之前。

## 总结

四条表面回退中一条是API失败，两条是真漏报，一条是正常样本被降级。