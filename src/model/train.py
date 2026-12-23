"""Fit TF-IDF + logistic regression and save it with its release version."""
import argparse
import os
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from dataset import load

MODEL_FILE = "maintenance_classifier.joblib"
VERSION_FILE = "model-version.txt"


def fit(texts, labels):
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
        ("classifier", LogisticRegression(C=10, max_iter=1000, class_weight="balanced", random_state=42)),
    ]).fit(texts, labels)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="/opt/ml/input/data/train")
    parser.add_argument("--model-dir", default="/opt/ml/model")
    args = parser.parse_args(argv)
    version = os.environ["RELEASE_VERSION"]
    files = sorted(Path(args.data_dir).glob("*.csv"))
    if len(files) != 1:
        raise ValueError(f"expected exactly one training CSV, found {len(files)}")
    texts, labels = load(files[0])
    model_dir = Path(args.model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(fit(texts, labels), model_dir / MODEL_FILE)
    (model_dir / VERSION_FILE).write_text(version + "\n", encoding="utf-8")
    print(f"trained release {version} on {len(texts)} rows from {files[0].name}")
