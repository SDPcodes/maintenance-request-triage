# Shared settings and the account check. Source this file from the other scripts.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export AWS_PAGER="" AWS_REGION=ap-south-1 AWS_DEFAULT_REGION=ap-south-1
STACK=maintenance-triage
GROUP="$STACK-models"

# EXPECTED_ACCOUNT_ID comes from .env locally (ignored by git) or a repository variable in GitHub.
if [[ -f .env ]]; then set -a; source .env; set +a; fi
: "${EXPECTED_ACCOUNT_ID:?Copy .env.example to .env and set EXPECTED_ACCOUNT_ID}"
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
if [[ "$ACCOUNT" != "$EXPECTED_ACCOUNT_ID" ]]; then
  echo "STOP: logged in to $ACCOUNT, expected $EXPECTED_ACCOUNT_ID. Nothing was changed." >&2; exit 2
fi
if [[ "${GITHUB_ACTIONS:-}" != true ]]; then
  plan=$(aws freetier get-account-plan-state --query '[accountPlanType,accountPlanStatus,accountPlanRemainingCredits.amount]' --output text)
  read -r type status credits <<< "$plan"
  if [[ "$type" != FREE || "$status" != ACTIVE ]]; then
    echo "STOP: this account is not on an active free plan ($plan). Nothing was changed." >&2; exit 2
  fi
  echo "Account $ACCOUNT, $AWS_REGION, free plan, \$$credits credits left" >&2
fi

stack_output() {
  aws cloudformation describe-stacks --stack-name "$1" --query "Stacks[0].Outputs[?OutputKey=='$2'].OutputValue | [0]" --output text
}
deploy_stack() { # name, template, then parameters
  local name="$1" template="$2"; shift 2
  aws cloudformation deploy --stack-name "$name" --template-file "$template" --no-fail-on-empty-changeset \
    --capabilities CAPABILITY_IAM ${@:+--parameter-overrides "$@"} >&2
}
