# 青盾：自进化金融欺诈识别智能体

当前版本是可运行的 Demo V0.5，包括透明规则基线、ChatAnywhere 大模型接入、结构化风险结果、浏览器界面和小型评测集。

## 快速启动

1. 安装 Python 3.10 或更高版本，并在安装时勾选 `Add Python to PATH`。
2. 双击 `start_demo.bat`，或者在项目目录执行 `python app.py`。
3. 浏览器打开 <http://127.0.0.1:8000>。

不配置 API Key 也能使用规则模式。

## 配置 ChatAnywhere

复制 `.env.example` 并重命名为 `.env`，填写：

```env
CHATANYWHERE_API_KEY=你的密钥
CHATANYWHERE_BASE_URL=https://api.chatanywhere.tech/v1
CHATANYWHERE_MODEL=deepseek-v3.2
LLM_TIMEOUT_SECONDS=60
```

`.env` 已被 Git 忽略。禁止将真实密钥提交到 GitHub。

## 评测

```powershell
python evaluate.py rules
python evaluate.py llm
python -m unittest discover -s tests -v
```

规则基线故意保持简单，用于和后续大模型、技能库版本比较，不代表最终效果。样例数据位于 `data/demo_cases.jsonl`，系统提示词位于 `prompts/fraud_detector_system.txt`。

## 下一阶段

- 扩充并人工复核 50—100 条案例；
- 保存预测轨迹和失败案例；
- 从失败案例中提炼候选技能；
- 建立 Hard Probe 与 Easy Probe；
- 比较技能更新前后的召回率、误报率和稳定性。

本项目仅用于比赛研究和风险提示，不构成公安、司法或银行的最终认定。真实数据必须脱敏。

## 阶段3.3
运行：`C:\Users\86135\anaconda3\python.exe -m src.self_play.stage33 --dry-run` 或 `--run`。结果见 `reports/self_play/stage_3_3/STAGE_3_3_REPORT.md`。旧validation不重跑，正式test继续封存。


## 阶段3.3.1
结构化输出稳定性与补充验收：`C:\Users\86135\anaconda3\python.exe -m src.self_play.stage331 --dry-run`。诊断、开发复算、Shadow Holdout和总结分别使用 `--diagnose`、`--run-development`、`--run-shadow-holdout`、`--summarize`。结果见 `reports/self_play/stage_3_3_1/STAGE_3_3_1_REPORT.md`。
## 阶段3.4

多轮自博弈与候选 Skill 进化：

```powershell
C:\Users\86135\anaconda3\python.exe -m src.self_play.stage34 --dry-run
C:\Users\86135\anaconda3\python.exe -m src.self_play.stage34
C:\Users\86135\anaconda3\python.exe -m src.self_play.stage34 --summarize
```

结果保存在 `data/self_play/v4/` 和 `reports/self_play/stage_3_4/`。本阶段只生成候选 Skill，不会自动写入正式 accepted 技能库；旧 validation、旧 Shadow Holdout 和正式 test 正文保持隔离。
## 阶段3.4.1

数据履历治理、Holdout隔离加固和SK002专项诊断全部使用本地已有结果，不调用外部API：

```powershell
C:\Users\86135\anaconda3\python.exe -m src.data_governance.stage341 --dry-run
C:\Users\86135\anaconda3\python.exe -m src.data_governance.stage341
C:\Users\86135\anaconda3\python.exe -m src.data_governance.stage341 --summarize
```

逐条数据履历位于 `data/governance/stage_3_4_1/`，报告位于 `reports/self_play/stage_3_4_1/`。该阶段不会重新运行旧validation、旧Holdout或正式test，也不会创建或晋升新Skill。
## 阶段3.4.2

中文金融欺诈技能发现数据扩展：

```powershell
C:\Users\86135\anaconda3\python.exe -m src.data_governance.stage342 --dry-run
C:\Users\86135\anaconda3\python.exe -m src.data_governance.stage342 --run-all
C:\Users\86135\anaconda3\python.exe -m src.data_governance.stage342 --resume
C:\Users\86135\anaconda3\python.exe -m src.data_governance.stage342 --summarize
```

结果位于 `data/governance/stage_3_4_2/`，报告位于 `reports/self_play/stage_3_4_2/`。数据仅允许用于技能发现、错误暴露和聚类，禁止作为正式测试集或对外性能基准。本阶段不修改、创建或晋升任何Skill。

## 阶段3.4.3

使用3.4.2接受的150条技能发现数据运行Base Solver，并在课程D进行SK002对照；疑似错误经双Judge确认后聚类：

```powershell
C:\Users\86135\anaconda3\python.exe -m src.self_play.stage343 --dry-run
C:\Users\86135\anaconda3\python.exe -m src.self_play.stage343 --run-all
C:\Users\86135\anaconda3\python.exe -m src.self_play.stage343 --resume
C:\Users\86135\anaconda3\python.exe -m src.self_play.stage343 --summarize
```

结果位于 `data/self_play/v5/stage_3_4_3/`，报告位于 `reports/self_play/stage_3_4_3/`。本阶段只形成错误簇和候选Skill方向，不创建或晋升正式Skill。
