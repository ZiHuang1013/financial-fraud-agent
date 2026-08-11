import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.self_play.formal_rounds import cli

if __name__ == "__main__":
    cli()
