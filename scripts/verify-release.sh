#!/usr/bin/env bash
# Check that the live endpoint reports the expected release and still recognises an electrical hazard.
# Usage: bash scripts/verify-release.sh EXPECTED_RELEASE
source "$(dirname "$0")/common.sh"
expected="${1:?Give the expected release}"
out=$(mktemp); trap 'rm -f "$out"' EXIT
aws sagemaker describe-endpoint --endpoint-name "$STACK-endpoint" --query '{Endpoint:EndpointName,Status:EndpointStatus,Updated:LastModifiedTime}' --output table
for attempt in 1 2 3; do # the first call can hit a cold start
  if aws sagemaker-runtime invoke-endpoint --endpoint-name "$STACK-endpoint" --content-type application/json \
      --body fileb://events/verify-electrical.json "$out" >/dev/null; then break; fi
  [[ "$attempt" != 3 ]] || exit 1
  sleep 5
done
python3 - "$out" "$expected" <<'PY'
import json, sys
result, expected = json.load(open(sys.argv[1])), sys.argv[2]
print(json.dumps(result))
if result["modelVersion"] != expected:
    raise SystemExit(f"FAILED: expected release {expected}, endpoint serves {result['modelVersion']}")
if result["category"] != "electrical":
    raise SystemExit(f"FAILED: electrical hazard was classified as {result['category']}")
print(f"VERIFIED: endpoint serves release {expected}")
PY
