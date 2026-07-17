from dataclasses import asdict, dataclass, field

@dataclass
class FraudAnalysis:
    risk_level: str
    risk_score: int
    fraud_type: str
    hit_signals: list[str] = field(default_factory=list)
    risk_reason: str = ""
    similar_case: str = ""
    follow_up_questions: list[str] = field(default_factory=list)
    intervention: list[str] = field(default_factory=list)
    manual_review: bool = False
    engine: str = "rules"
    model: str = ""
    usage: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)
