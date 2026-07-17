import json
from pathlib import Path
from src.detector import FraudDetector, LLMFraudDetector

def main(engine="rules"):
    detector = LLMFraudDetector() if engine == "llm" else FraudDetector()
    cases = [json.loads(x) for x in Path("data/demo_cases.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    correct, rows = 0, []
    for case in cases:
        result = detector.analyze(case["text"], case["amount"])
        ok = result.risk_level == case["label"]; correct += ok
        rows.append({"id":case["id"],"expected":case["label"],"predicted":result.risk_level,"correct":ok})
    print(json.dumps({"engine":engine,"accuracy":round(correct/len(cases),3),"correct":correct,"total":len(cases),"details":rows}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv)>1 else "rules")
