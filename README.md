# 青盾：自进化金融欺诈识别智能体

当前版本是可运行的团队 Demo，包括透明规则基线、ChatAnywhere 大模型接入、结构化风险结果、青盾手机银行风格原型和小型评测集。

## 快速启动

1. 安装 Python 3.10 或更高版本，并在安装时勾选 `Add Python to PATH`。
2. 在项目目录执行 `python app.py`。
3. 浏览器打开 <http://127.0.0.1:8000> 查看队友原有 Agent Demo，打开 <http://127.0.0.1:8000/qingdun/> 查看青盾完整原型。

不配置 API Key 也能使用规则模式。

青盾原型会在本地调用团队 Agent 的 `/api/analyze` 接口；接口不可用时保留本地语境风控结果。截图 OCR 仅在 macOS 上调用 Apple Vision，图片在本机临时处理并立即删除；其他系统仍可使用手动输入和规则模式。风险处置凭证通过本地 `/api/report` 接口生成 PDF。

如需单独查看青盾原型的说明、接口字段和演示路径，见 [`web/qingdun/README.md`](web/qingdun/README.md)。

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
