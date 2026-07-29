# 阶段3.4.2报告

本阶段补充的是“技能发现材料”，不是正式测试集，也没有训练或晋升新Skill。

共生成181条候选，经本地检查和两个不同模型独立复核后接受150条，
拒绝28条，争议3条。接受数据仅允许用于错误暴露、错误聚类和后续候选Skill提取。

原有174条是模型共识银标签，来源与用途混合，并非174条人工金标准或独立测试集，因此不能全部当测试集。

五组课程：{'A': 30, 'B': 30, 'C': 30, 'D': 30, 'E': 30}；标签：{'fraud': 50, 'normal': 50, 'insufficient': 50}；难度：{'easy': 50, 'standard': 49, 'hard': 51}。
多轮51条，含干扰信息150条，构造类型：{'real_case_reconstructed': 36, 'controlled_synthetic': 89, 'manual_constructed': 25}。

双Judge一致率98.34%。API调用83次，失败0次，
费用估算1.7193元。这里的模型复核不等于人工专家审核。

隔离审计：未读取或运行正式test、旧validation、旧shadow holdout与CAND-SK-006 holdout；
未修改SK002，未创建、提取或晋升Skill。下一阶段可在这些数据上运行Solver并形成错误簇，但正式评测仍需独立封存集。

## 数据访问说明

正式test、旧validation、旧shadow holdout和CAND-SK-006 holdout均未读取或运行。首次本地历史去重曾在Agent流程结束后读取完整174条银标文本，未发送API、未影响生成或标签；现已改为仅用94条skill_discovery台账哈希做精确重复检查，并在`data_access_audit.json`保留事件记录。
