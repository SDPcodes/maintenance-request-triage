import csv
from pathlib import Path

LABELS = ("appliance", "electrical", "general", "plumbing")


def load(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    unknown = {row["label"] for row in rows} - set(LABELS)
    if not rows or unknown:
        raise ValueError(f"dataset is empty or has unknown labels: {sorted(unknown)}")
    return [row["text"] for row in rows], [row["label"] for row in rows]
