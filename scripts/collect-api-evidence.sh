#!/usr/bin/env bash
# Call the live API in normal use and under each simulated failure, and save every response.
# Usage: bash scripts/collect-api-evidence.sh [OUTPUT_FOLDER]
source "$(dirname "$0")/common.sh"
out="${1:-docs/evidence/api}"; mkdir -p "$out"
trap 'bash scripts/deploy-api.sh none >/dev/null 2>&1 || echo "WARNING: could not switch the simulated failure off" >&2' EXIT
call() { # result name, event name, extra arguments
  local name="$1" event="$2"; shift 2
  { echo "# $(date -u +%Y-%m-%dT%H:%M:%SZ)  POST /requests with events/$event.json $*"; bash scripts/call-api.sh "events/$event.json" "$@" 2>/dev/null; } > "$out/$name.txt"
  echo "$name: $(tail -1 "$out/$name.txt")"
}
bash scripts/deploy-api.sh none >/dev/null 2>&1
call 00-warm-up request-normal; rm "$out/00-warm-up.txt"   # wakes the serverless endpoint
call 01-unsigned request-normal --unsigned & call 02-normal request-normal & call 03-personal-details request-details-in-text & wait
call 04-hazard request-hazard & call 05-prompt-injection request-injection & call 06-invalid-request request-invalid & wait
n=7
for failure in classifier_down foundation_model_down invalid_output unsafe_output; do
  bash scripts/deploy-api.sh "$failure" >/dev/null 2>&1
  call "$(printf %02d $n)-simulated-$failure" request-hazard; n=$((n + 1))
done
