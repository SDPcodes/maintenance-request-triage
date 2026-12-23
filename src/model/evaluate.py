"""Score a packaged model on the held-out test set and write evaluation.json."""
import argparse
import json
import tarfile
import tempfile
from pathlib import Path

import joblib
from sklearn.metrics import classification_report, confusion_matrix

from dataset import LABELS, load
from train import MODEL_FILE, VERSION_FILE


def score(model, version, texts, labels):
    predictions = model.predict(texts)
    report = classification_report(labels, predictions, labels=LABELS, output_dict=True, zero_division=0)
    return {
        "modelVersion": version,
        "testCount": len(labels),
        "metrics": {
            "electrical_recall": {"value": report["electrical"]["recall"]},
            "macro_f1": {"value": report["macro avg"]["f1-score"]},
            "minimum_class_recall": {"value": min(report[label]["recall"] for label in LABELS)},
        },
        "recallByClass": {label: report[label]["recall"] for label in LABELS},
        "confusionMatrix": {"labels": LABELS, "rows": confusion_matrix(labels, predictions, labels=LABELS).tolist()},
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="/opt/ml/processing/model/model.tar.gz")
    parser.add_argument("--data", default="/opt/ml/processing/data/test.csv")
    parser.add_argument("--report", default="/opt/ml/processing/evaluation/evaluation.json")
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory() as folder:
        with tarfile.open(args.model, "r:gz") as archive:
            archive.extractall(folder, filter="data")
        model = joblib.load(Path(folder) / MODEL_FILE)
        version = (Path(folder) / VERSION_FILE).read_text(encoding="utf-8").strip()
    result = json.dumps(score(model, version, *load(args.data)), indent=2)
    report = Path(args.report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(result + "\n", encoding="utf-8")
    print(result)
