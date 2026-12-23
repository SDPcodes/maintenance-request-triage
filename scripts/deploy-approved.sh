#!/usr/bin/env bash
# Deploy one approved model version and confirm the live endpoint serves it.
# Run by .github/workflows/deploy-approved.yml. The approval check follows the workshop script.
# Usage: bash scripts/deploy-approved.sh MODEL_PACKAGE_ARN
source "$(dirname "$0")/common.sh"
arn="${1:?Give a model package ARN}"
if [[ ! "$arn" =~ ^arn:aws:sagemaker:$AWS_REGION:$ACCOUNT:model-package/$GROUP/[1-9][0-9]*$ ]]; then
  echo "Use a versioned model package ARN from $GROUP in this account" >&2; exit 2
fi
read -r approval status image model version <<< "$(aws sagemaker describe-model-package --model-package-name "$arn" \
  --query '[ModelApprovalStatus,ModelPackageStatus,InferenceSpecification.Containers[0].Image,InferenceSpecification.Containers[0].ModelDataUrl,CustomerMetadataProperties.ReleaseVersion]' --output text)"
if [[ "$approval" != Approved || "$status" != Completed ]]; then
  echo "BLOCKED: model package is $approval / $status. Only Approved versions can be deployed." >&2; exit 3
fi
bucket=$(stack_output "$STACK-assets" Bucket)
repo=$(stack_output "$STACK-assets" ImageRepositoryUri)
if [[ "$model" != "s3://$bucket/models/"* || "$image" != "$repo@sha256:"* ]]; then
  echo "BLOCKED: the package does not use this project's artifacts" >&2; exit 3
fi
previous=$(stack_output "$STACK-endpoint" ModelPackageArn 2>/dev/null || echo none)
echo "Previous package: $previous"
echo "Deploying package: $arn (release $version)"
if ! deploy_stack "$STACK-endpoint" infra/endpoint.yaml "ImageUri=$image" "ModelDataUrl=$model" \
    "ServingRoleArn=$(stack_output "$STACK-assets" ServingRoleArn)" "ModelPackageArn=$arn"; then
  aws cloudformation describe-stack-events --stack-name "$STACK-endpoint" --max-items 20 --output table \
    --query "StackEvents[?contains(ResourceStatus,'FAILED')].[LogicalResourceId,ResourceStatusReason]" >&2 || true
  exit 1
fi
bash scripts/verify-release.sh "$version"
[[ "$previous" == none || "$previous" == "$arn" ]] || echo "To roll back, run this workflow again with: $previous"
