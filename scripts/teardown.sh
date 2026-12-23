#!/usr/bin/env bash
# Delete every AWS resource this project created. Run only after the evidence and demo are complete.
source "$(dirname "$0")/common.sh"
read -r -p "Delete all $STACK resources in account $ACCOUNT? Type 'delete' to continue: " answer
[[ "$answer" == delete ]] || { echo "Nothing was deleted."; exit 1; }
remove_stack() { aws cloudformation delete-stack --stack-name "$1"; aws cloudformation wait stack-delete-complete --stack-name "$1"; echo "Deleted $1"; }
bucket=$(stack_output "$STACK-assets" Bucket)
remove_stack "$STACK-api"
remove_stack "$STACK-endpoint"
remove_stack "$STACK-github"
for arn in $(aws sagemaker list-model-packages --model-package-group-name "$GROUP" --query 'ModelPackageSummaryList[].ModelPackageArn' --output text); do
  aws sagemaker delete-model-package --model-package-name "$arn"
done
remove_stack "$STACK-pipeline"
aws s3 rm "s3://$bucket" --recursive --only-show-errors
remove_stack "$STACK-assets"
for group in /aws/sagemaker/TrainingJobs /aws/sagemaker/ProcessingJobs "/aws/sagemaker/Endpoints/$STACK-endpoint"; do
  aws logs delete-log-group --log-group-name "$group" 2>/dev/null || true
done
echo "Remaining stacks:"; aws cloudformation describe-stacks --query "Stacks[?starts_with(StackName,'$STACK')].StackName" --output text
