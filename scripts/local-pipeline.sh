#!/usr/bin/env bash
# Train, evaluate and gate one model locally in the same container SageMaker uses. No AWS calls.
# Usage: bash scripts/local-pipeline.sh RELEASE TRAINING_CSV
set -euo pipefail
cd "$(dirname "$0")/.."
release="${1:?Give a release name}"; training="${2:?Give a training CSV}"
image="${IMAGE:-mrt:dev}"; out="$PWD/artifacts/$release"
[[ "$release" =~ ^[A-Za-z0-9][A-Za-z0-9.-]{0,60}$ ]] || { echo "Invalid release name" >&2; exit 2; }
docker image inspect "$image" >/dev/null 2>&1 || docker build -q --platform linux/amd64 -t "$image" .
mkdir -p "$out/input" "$out/model"
cp "$training" "$out/input/train.csv"
run() { docker run --rm --platform linux/amd64 --network none -v "$out:/work" -v "$PWD/data:/data:ro" "$@"; }
run -e "RELEASE_VERSION=$release" "$image" train --data-dir /work/input --model-dir /work/model
tar -C "$out/model" -czf "$out/model.tar.gz" maintenance_classifier.joblib model-version.txt
run "$image" evaluate --model /work/model.tar.gz --data /data/test.csv --report /work/evaluation.json
python3 pipeline/local_gate.py "$out/evaluation.json"
