"""Source collection entry point.

The first release uses a manually verified registry in pipeline.py. Network
collection is intentionally not automatic: an official page must be opened and
reviewed before its metadata is admitted as verified.
"""
from src.data.pipeline import source_rows, write_jsonl, DATA
if __name__ == "__main__": write_jsonl(DATA/'sources'/'source_registry.jsonl', source_rows())
