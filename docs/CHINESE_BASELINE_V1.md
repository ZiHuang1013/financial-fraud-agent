# 中文基线预实验运行说明

## 规则版200条

```powershell
python run_chinese_baseline.py --engine rule --split dev validation test --output outputs/chinese_baseline_v1/rule
```

## 基础LLM 40条冒烟

```powershell
python run_chinese_baseline.py --engine llm --mode smoke --sample-size 40 --split dev validation --skills none --output outputs/chinese_baseline_v1/smoke/llm_baseline
```

## SK002 40条冒烟

```powershell
python run_chinese_baseline.py --engine llm --mode smoke --sample-size 40 --split dev validation --skills SK002 --output outputs/chinese_baseline_v1/smoke/llm_sk002
```

如果网络中断，使用`resume_chinese_smoke.py`或控制字符容错版`resume_chinese_smoke_v2.py`断点续跑。`.env`必须含`CHATANYWHERE_API_KEY`，但不得提交该文件。

## 配对分析

```powershell
python run_chinese_baseline.py --compare outputs/chinese_baseline_v1/smoke/llm_baseline/predictions.jsonl outputs/chinese_baseline_v1/smoke/llm_sk002/predictions.jsonl
```

封存测试集当前没有运行大模型。所有结果均为未完成人工双审数据上的预实验。

