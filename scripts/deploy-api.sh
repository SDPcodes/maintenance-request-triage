#!/usr/bin/env bash
# Deploy the authenticated API. Optional argument: a failure to simulate (default: none).
source "$(dirname "$0")/common.sh"
bucket=$(stack_output "$STACK-assets" Bucket)
mkdir -p .build
aws cloudformation package --template-file infra/api.yaml --s3-bucket "$bucket" --s3-prefix api --output-template-file .build/api.yaml >/dev/null
aws cloudformation deploy --stack-name "$STACK-api" --template-file .build/api.yaml --no-fail-on-empty-changeset \
  --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND \
  --parameter-overrides "EndpointName=$STACK-endpoint" "SimulateFailure=${1:-none}" >&2
echo "API: $(stack_output "$STACK-api" ApiUrl)  simulated failure: ${1:-none}"
