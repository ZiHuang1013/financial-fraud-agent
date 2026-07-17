# 青盾：自进化金融反诈智能体

面向青年转账场景的轻量反诈 Demo。系统读取转账语境或聊天文本，输出风险等级、诈骗类型、命中信号、解释、追问与干预建议；后续通过红队案例生成、裁判评测、失败驱动技能更新和跨轮回放实现可审计的“自我进化”。

## 当前阶段

- `MVP-0`：规则型离线 Demo，可直接运行，不需要 API Key。
- `MVP-1`：接入大模型，完成结构化反诈判断与案例检索。
- `MVP-2`：接入 Challenger、Judge、Skill Analyzer 和 Replay。
- 正式阶段：收集并标注真实授权数据，完成固定测试集和消融实验。

## 快速运行

```powershell
python -m src.demo
python -m unittest discover -s tests -v
```

## 目录

```text
data/               示例案例、后续标注数据
docs/               设计文档与协作说明
src/detector/       反诈判断、规则和输出结构
src/evolution/      红队、裁判、技能更新与回放接口
src/retrieval/      案例检索接口
tests/              自动测试
```

## 协作约定

1. `main` 只保留可运行版本。
2. 功能分支建议：`agent-dev`、`frontend-dev`、`data-dev`。
3. 禁止提交密码、API Key、身份证号、银行卡号、手机号和未经授权的聊天记录。
4. 第三方论文仓库不复制进本仓库，只在文档中引用来源。
5. 每次提交尽量只完成一个明确任务，并附测试结果。

## 参考工作

- Ctx2Skill：对抗式技能发现与 Cross-Time Replay
- Agent0：能力边界任务和不确定性筛选
- OPID：episode-level / step-level 层次化技能
- MultiAgent4Fraud：欺诈场景、行为轨迹检测与防御评测
- RogueAgent：多智能体适应、共享反思与干预研究

本项目仅用于比赛原型和研究演示，不替代银行风控、公安机关判断或法律意见。

