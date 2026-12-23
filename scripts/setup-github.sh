#!/usr/bin/env bash
# One-time setup: let this repository's main branch assume the deploy role, with no stored AWS keys.
# Usage: bash scripts/setup-github.sh OWNER/REPO
source "$(dirname "$0")/common.sh"
repo="${1:?Give OWNER/REPO}"
# Newer repositories use a token subject that includes numeric IDs, so ask GitHub which form applies.
prefix=$(gh api "repos/$repo/actions/oidc/customization/sub" --jq '.sub_claim_prefix // empty' 2>/dev/null || true)
subject="${prefix:-repo:$repo}:ref:refs/heads/main"
echo "GitHub token subject: $subject"
deploy_stack "$STACK-github" infra/github.yaml "Subject=$subject" "ServingRoleArn=$(stack_output "$STACK-assets" ServingRoleArn)" \
  "PackageGroup=$GROUP" "EndpointStack=$STACK-endpoint" "AssetsStack=$STACK-assets"
gh variable set EXPECTED_ACCOUNT_ID --repo "$repo" --body "$ACCOUNT"
gh variable set AWS_DEPLOY_ROLE_ARN --repo "$repo" --body "$(stack_output "$STACK-github" DeployRoleArn)"
