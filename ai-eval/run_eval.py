from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ai.pipeline import ClassificationPipeline, detect_language
from app.ai.types import ClassifyInput


def main() -> None:
    cs_path = Path(__file__).resolve().parent / "contrast_set.jsonl"
    rows = [json.loads(line) for line in cs_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    pipeline = ClassificationPipeline(llm_allowed_restricted=True)
    inputs = [
        ClassifyInput(
            content_item_id=uuid.uuid4(),
            snapshot_id=uuid.uuid4(),
            text=r["text"],
            language_hint=detect_language(r["text"]),
            platform="youtube",
            is_demo=True,
        )
        for r in rows
    ]
    outputs = pipeline.classify(inputs)

    correct = 0
    for row, out in zip(rows, outputs):
        if out.predicted_category == row["expected_category"]:
            correct += 1
        else:
            print(f"MISMATCH {row['id']}: expected={row['expected_category']} got={out.predicted_category}")

    print(f"Contrast set smoke evaluation: {correct}/{len(rows)} matched ({correct / len(rows):.1%})")


if __name__ == "__main__":
    main()
