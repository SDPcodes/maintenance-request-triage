#!/usr/bin/env bash
# Run all tests in the project image. No AWS calls.
set -euo pipefail
cd "$(dirname "$0")/.."
docker build -q --platform linux/amd64 -t mrt:dev . >/dev/null
docker run --rm --platform linux/amd64 --network none -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD:/repo:ro" -w /repo --entrypoint python mrt:dev -m unittest discover -s tests -v
