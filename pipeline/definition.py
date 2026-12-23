"""Build the SageMaker Pipeline: train -> evaluate -> gate -> register or fail.

The structure follows the workshop pipeline. The three-metric gate, the runtime
parameters and the single image are changes made for this project.
"""
import argparse
import json
from pathlib import Path

CRITERIA = json.loads((Path(__file__).parent / "release-criteria.json").read_text())


def param(name):
    return {"Get": f"Parameters.{name}"}


def s3_input(name, uri):
    return {"InputName": name, "S3Input": {
        "S3Uri": uri, "LocalPath": f"/opt/ml/processing/{name}", "S3DataType": "S3Prefix",
        "S3InputMode": "File", "S3DataDistributionType": "FullyReplicated"}}


def build(bucket, job_role, package_group):
    model_uri = {"Get": "Steps.TrainModel.ModelArtifacts.S3ModelArtifacts"}

    def report_path(*tail):
        return {"Std:Join": {"On": "/", "Values": [
            f"s3://{bucket}/evaluation", {"Get": "Execution.PipelineExecutionId"}, *tail]}}

    train = {"Name": "TrainModel", "Type": "Training", "Arguments": {
        "RoleArn": job_role,
        "AlgorithmSpecification": {"TrainingImage": param("ImageUri"), "TrainingInputMode": "File"},
        "InputDataConfig": [{"ChannelName": "train", "DataSource": {"S3DataSource": {
            "S3DataType": "S3Prefix", "S3Uri": param("TrainDataUri"), "S3DataDistributionType": "FullyReplicated"}}}],
        "OutputDataConfig": {"S3OutputPath": f"s3://{bucket}/models"},
        "ResourceConfig": {"InstanceType": "ml.m5.large", "InstanceCount": 1, "VolumeSizeInGB": 5},
        "StoppingCondition": {"MaxRuntimeInSeconds": 600},
        "Environment": {"RELEASE_VERSION": param("ReleaseVersion")},
        "EnableNetworkIsolation": True}}
    evaluate = {"Name": "EvaluateModel", "Type": "Processing",
        "PropertyFiles": [{"PropertyFileName": "EvaluationReport", "OutputName": "evaluation", "FilePath": "evaluation.json"}],
        "Arguments": {
            "RoleArn": job_role,
            "AppSpecification": {"ImageUri": param("ImageUri"),
                                 "ContainerEntrypoint": ["python", "/opt/program/main.py", "evaluate"]},
            "ProcessingInputs": [s3_input("model", model_uri), s3_input("data", param("TestDataUri"))],
            "ProcessingResources": {"ClusterConfig": {
                "InstanceType": "ml.t3.medium", "InstanceCount": 1, "VolumeSizeInGB": 5}},
            "ProcessingOutputConfig": {"Outputs": [{"OutputName": "evaluation", "S3Output": {
                "S3Uri": report_path(), "LocalPath": "/opt/ml/processing/evaluation", "S3UploadMode": "EndOfJob"}}]},
            "NetworkConfig": {"EnableNetworkIsolation": True},
            "StoppingCondition": {"MaxRuntimeInSeconds": 600}}}
    register = {"Name": "RegisterCandidate", "Type": "RegisterModel", "Arguments": {
        "ModelPackageGroupName": package_group,
        "ModelApprovalStatus": "PendingManualApproval",
        "CustomerMetadataProperties": {"ReleaseVersion": param("ReleaseVersion")},
        "InferenceSpecification": {
            "Containers": [{"Image": param("ImageUri"), "ModelDataUrl": model_uri}],
            "SupportedContentTypes": ["application/json"],
            "SupportedResponseMIMETypes": ["application/json"],
            "SupportedRealtimeInferenceInstanceTypes": ["ml.m5.large"]},
        "ModelMetrics": {"ModelQuality": {"Statistics": {
            "ContentType": "application/json", "S3Uri": report_path("evaluation.json")}}}}}
    gate = {"Name": "QualityGate", "Type": "Condition", "Arguments": {
        # SageMaker requires every condition in the list to be true.
        "Conditions": [{
            "Type": "GreaterThanOrEqualTo",
            "LeftValue": {"Std:JsonGet": {
                "PropertyFile": {"Get": "Steps.EvaluateModel.PropertyFiles.EvaluationReport"},
                "Path": f"metrics.{metric}.value"}},
            "RightValue": minimum} for metric, minimum in CRITERIA.items()],
        "IfSteps": [register],
        "ElseSteps": [{"Name": "RejectModel", "Type": "Fail", "Arguments": {
            "ErrorMessage": "Model rejected: it does not meet every release criterion."}}]}}
    return {"Version": "2020-12-01",
            "Parameters": [{"Name": name, "Type": "String"}
                           for name in ("ReleaseVersion", "ImageUri", "TrainDataUri", "TestDataUri")],
            "Steps": [train, evaluate, gate]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--job-role", required=True)
    parser.add_argument("--package-group", required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.bucket, args.job_role, args.package_group), indent=2))


if __name__ == "__main__":
    main()
