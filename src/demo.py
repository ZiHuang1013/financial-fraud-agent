import json

from src.detector import FraudDetector


def main() -> None:
    detector = FraudDetector()
    samples = [
        ("客服说要退款，让我下载会议软件并共享屏幕。", 3200),
        ("给同学转上周聚餐的费用，已经电话确认。", 86),
        ("投资群老师说有内部消息，要求今晚限时入金并且不要告诉家人。", 12000),
    ]
    for text, amount in samples:
        print(json.dumps(detector.analyze(text, amount).to_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

