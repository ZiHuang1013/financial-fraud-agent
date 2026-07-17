from dataclasses import dataclass, field


@dataclass
class ProbeCase:
    case_id: str
    text: str
    expected_label: str
    expected_fraud_type: str
    rubrics: list[str] = field(default_factory=list)


@dataclass
class Skill:
    skill_id: str
    name: str
    description: str
    content: str
    source_case_ids: list[str]
    status: str = "candidate"
    version: int = 1


class Challenger:
    def generate_variants(self, cases: list[ProbeCase]) -> list[ProbeCase]:
        raise NotImplementedError


class Judge:
    def evaluate(self, case: ProbeCase, prediction: dict) -> dict:
        raise NotImplementedError


class SkillAnalyzer:
    def extract(self, failed_trajectories: list[dict]) -> list[Skill]:
        raise NotImplementedError


class ReplaySelector:
    def select_best(self, versions: list[dict], hard_probes: list[ProbeCase], easy_probes: list[ProbeCase]) -> dict:
        raise NotImplementedError

