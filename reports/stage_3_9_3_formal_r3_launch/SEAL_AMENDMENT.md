# R3启动封签更正记录

封签脚本在同一次运行中先计算、后写入 `configs/formal_evolution/round_mapping.json`，因此封签保存的是写入前哈希。当前文件来自封签提交 `30b0e9a`，Git 工作树无修改，内容符合已冻结的 R3/R4/R5 轮次定义。

本更正仅把 `input_hashes.json` 中 `round_mapping` 的哈希更新为封签提交内实际文件哈希 `94650576dcbb9995b07b52f210ea522409a99173f6704d9f23e0c89536efe717`。其他实验输入哈希、数据权限、配额、门槛和正式测试封存状态均未改变。
