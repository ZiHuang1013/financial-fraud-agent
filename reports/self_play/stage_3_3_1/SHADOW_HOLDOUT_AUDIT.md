# Shadow Holdout审计

- 旧文件行数：0。
- HOLD API请求：0。
- 结论：never_accessed_by_solver。
- 阶段3.3存在同一题多次调用现象，但request_id本身没有重复；根因是动态Skill时间戳参与提示词哈希。
