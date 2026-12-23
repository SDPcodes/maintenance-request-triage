#!/usr/bin/env bash
# Send a request to the API, signed with your AWS credentials. Usage: bash scripts/call-api.sh FILE [--unsigned]
source "$(dirname "$0")/common.sh"
file="${1:?Give a JSON file from events/}"
url=$(stack_output "$STACK-api" ApiUrl)
if [[ "${2:-}" == --unsigned ]]; then
  curl -sS -w '\nHTTP %{http_code}\n' -H 'Content-Type: application/json' --data-binary "@$file" "$url"; exit
fi
eval "$(aws configure export-credentials --format env)"
# Credentials go through stdin so they do not appear in the process list.
curl -sS -w '\nHTTP %{http_code}\n' --aws-sigv4 "aws:amz:$AWS_REGION:execute-api" -H 'Content-Type: application/json' \
  -H "x-amz-security-token: ${AWS_SESSION_TOKEN:-}" --data-binary "@$file" --config - "$url" <<< "user = \"$AWS_ACCESS_KEY_ID:$AWS_SECRET_ACCESS_KEY\"" \
  | python3 -c 'import json,sys; body,code=sys.stdin.read().rstrip().rsplit("\n",1); print(json.dumps(json.loads(body),indent=2)); print(code)'
