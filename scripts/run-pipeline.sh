#!/usr/bin/env bash
# Build the image if needed, update the pipeline, run it and wait for the result.
# Usage: bash scripts/run-pipeline.sh RELEASE [TRAINING_CSV]
source "$(dirname "$0")/common.sh"
release="${1:?Give a release name, for example v1}"; training="${2:-data/train.csv}"
[[ "$release" =~ ^[A-Za-z0-9][A-Za-z0-9.-]{0,60}$ ]] || { echo "Invalid release name" >&2; exit 2; }

deploy_stack "$STACK-assets" infra/assets.yaml
bucket=$(stack_output "$STACK-assets" Bucket)
repo=$(stack_output "$STACK-assets" ImageRepositoryUri)
job_role=$(stack_output "$STACK-assets" JobRoleArn)

# The tag is a hash of everything in the image, so unchanged code is never rebuilt.
tag=$(cat Dockerfile requirements.txt src/model/*.py | shasum -a 256 | cut -c1-16)
digest_of() { aws ecr describe-images --repository-name "${repo#*/}" --image-ids "imageTag=$tag" --query 'imageDetails[0].imageDigest' --output text; }
if ! digest=$(digest_of 2>/dev/null); then
  aws ecr get-login-password | docker login --username AWS --password-stdin "${repo%%/*}" >/dev/null 2>&1
  # SageMaker needs a single-platform Docker v2 manifest (approach from the workshop repo).
  docker buildx build --platform linux/amd64 --provenance=false --sbom=false --tag "$repo:$tag" \
    --output type=registry,oci-mediatypes=false . >&2
  digest=$(digest_of)
fi
image="$repo@$digest"

upload() { local key; key="data/$(shasum -a 256 "$1" | cut -c1-16)/$2"; aws s3 cp --only-show-errors "$1" "s3://$bucket/$key"; echo "s3://$bucket/$key"; }
train_uri=$(upload "$training" train.csv)
test_uri=$(upload data/test.csv test.csv)

mkdir -p .build
python3 pipeline/definition.py --bucket "$bucket" --job-role "$job_role" --package-group "$GROUP" > .build/pipeline.json
key="pipeline/$(shasum -a 256 .build/pipeline.json | cut -c1-16).json"
aws s3 cp --only-show-errors .build/pipeline.json "s3://$bucket/$key"
deploy_stack "$STACK-pipeline" infra/pipeline.yaml "Bucket=$bucket" "DefinitionKey=$key" "JobRoleArn=$job_role" \
  "ImageRepositoryName=${repo#*/}" "PackageGroup=$GROUP"

execution=$(aws sagemaker start-pipeline-execution --pipeline-name "$STACK-pipeline" \
  --pipeline-execution-display-name "${release//./-}" --pipeline-parameters "Name=ReleaseVersion,Value=$release" \
  "Name=ImageUri,Value=$image" "Name=TrainDataUri,Value=$train_uri" "Name=TestDataUri,Value=$test_uri" \
  --query PipelineExecutionArn --output text)
echo "Started $execution" >&2
while status=$(aws sagemaker describe-pipeline-execution --pipeline-execution-arn "$execution" --query PipelineExecutionStatus --output text); do
  [[ "$status" == Executing || "$status" == Stopping ]] || break
  sleep 15
done
report=$(aws s3 cp --only-show-errors "s3://$bucket/evaluation/${execution##*/}/evaluation.json" - 2>/dev/null || echo null)
steps=$(aws sagemaker list-pipeline-execution-steps --pipeline-execution-arn "$execution" --sort-order Ascending \
  --query 'PipelineExecutionSteps[].{step:StepName,status:StepStatus,started:StartTime,ended:EndTime,reason:FailureReason,metadata:Metadata}' --output json)
python3 -c 'import json,sys; print(json.dumps({"execution":sys.argv[1],"release":sys.argv[2],"status":sys.argv[3],"steps":json.loads(sys.argv[4]),"evaluation":json.loads(sys.argv[5])},indent=2))' \
  "$execution" "$release" "$status" "$steps" "$report"
[[ "$status" == Succeeded ]]
