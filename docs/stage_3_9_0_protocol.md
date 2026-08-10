# 阶段3.9.0：三轮Auto Skill自进化冻结协议

## 结论

3.9.0只冻结赛场，不运行自进化、不调用外部API、不生成Auto Skill。后续每一轮只有完整完成八步，才能标记为自进化完成：

1. 人划定赛道和安全边界；
2. Challenger针对当前Solver出题；
3. 双Data Judge审核题目、标签和证据；
4. 当前Solver使用当前Skill库答题；
5. 双Error Judge确认真实错误；
6. 按底层原因聚类，由Agent自动提取或修改Skill；
7. Skill Critic审核并隔离验证；
8. 更新Agent并回放新旧题。

## 三轮状态传递

```text
Base --完整R1--> Auto-R1 --完整R2--> Auto-R2 --完整R3--> Auto-R3
                                      ↓
        Cross-Time Replay比较Base/R1/R2/R3，选Auto-Best
                                      ↓
             Router每次按需加载0—2个Auto Skill
```

R1覆盖六条银行业务赛道并广泛发现；R2只攻击R1剩余错误和副作用；R3进行跨赛道、多轮和冲突压力测试。每轮都保存Skill快照，最后一轮不自动胜出。

## 人和Agent的边界

人负责业务赛道、事实、安全、Schema、验收门槛和发布审批。Agent负责从当前Solver经双Judge确认的失败簇中提出Skill。人工编写的LIB-SK-001至006固定为Expert-Seed，只用于对照；007是历史失败驱动原型，不属于正式Auto-R1。

## 数据隔离

构建某Skill的案例不得作为该Skill的独立有效性证据。近重复案例必须位于同一侧。formal_test在3.9.0—3.10期间只允许读取标识、哈希、数量和封存状态，方案冻结后只运行一次。

## 金融安全边界

Solver必须分别输出诈骗判断、交易风险和建议干预。信息不足仍可具有高交易风险，并建议暂停、加强认证或人工核验；生成式模型不能单独冻结账户。

## Skill准入

只有来源完整、Critic通过、隔离案例至少修复1条、修复数大于新增错误、没有新增明确诈骗漏报、没有严重正常业务误干预的候选，才可进入下一轮Agent。否则修改、合并、观察、限定路由或拒绝。

## 可执行校验

```powershell
python -m tools.validate_stage_3_9_0 --json
python -m unittest tests.test_stage_3_9_0_protocol -v
```

两条命令均为离线校验，不访问API。
