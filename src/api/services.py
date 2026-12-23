"""Calls to SageMaker and Bedrock. Every failure becomes a DependencyError.

SIMULATE_FAILURE is a deployment setting used to demonstrate failure handling. It is "none" in normal use.
"""
import json
import os

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

CATEGORIES = {"electrical", "plumbing", "appliance", "general"}


class DependencyError(RuntimeError):
    pass


def _client(name, read_timeout):
    # One attempt only: API Gateway stops waiting at 30 seconds, so falling back beats retrying.
    return boto3.client(name, config=Config(connect_timeout=2, read_timeout=read_timeout,
                                            retries={"total_max_attempts": 1}))


class Services:
    def __init__(self):
        self.runtime = _client("sagemaker-runtime", 14)  # allows for a serverless cold start
        self.bedrock = _client("bedrock-runtime", 6)
        self.table = boto3.resource("dynamodb", config=Config(
            connect_timeout=2, read_timeout=3, retries={"total_max_attempts": 2})).Table(os.environ["TABLE_NAME"])
        self.failure = os.environ.get("SIMULATE_FAILURE", "none")

    def save(self, item):
        try:
            self.table.put_item(Item=item)
        except (BotoCoreError, ClientError) as error:
            raise DependencyError("storage") from error

    def classify(self, text):
        if self.failure == "classifier_down":
            raise DependencyError("classifier (simulated)")
        try:
            response = self.runtime.invoke_endpoint(
                EndpointName=os.environ["ENDPOINT_NAME"], ContentType="application/json",
                Body=json.dumps({"text": text}).encode())
            result = json.loads(response["Body"].read())
            score = float(result["score"])
            if result["category"] not in CATEGORIES or not 0 <= score <= 1:
                raise ValueError("unexpected prediction")
            return {"category": result["category"], "score": score, "modelVersion": str(result["modelVersion"])}
        except (BotoCoreError, ClientError, ValueError, KeyError, TypeError) as error:
            raise DependencyError("classifier") from error

    def guard(self, text, source):
        """Return (text after masking, True if blocked, True if anything was changed or blocked)."""
        try:
            result = self.bedrock.apply_guardrail(
                guardrailIdentifier=os.environ["GUARDRAIL_ID"], guardrailVersion=os.environ["GUARDRAIL_VERSION"],
                source=source, content=[{"text": {"text": text}}])
            if result["action"] == "NONE":
                return text, False, False
            blocked = '"BLOCKED"' in json.dumps(result.get("assessments", []), default=str)
            outputs = result.get("outputs") or []
            if blocked or not outputs:
                return "", True, True
            return outputs[0]["text"], False, True
        except (BotoCoreError, ClientError, KeyError) as error:
            raise DependencyError("guardrail") from error

    def generate(self, system, prompt):
        if self.failure == "foundation_model_down":
            raise DependencyError("foundation model (simulated)")
        if self.failure == "invalid_output":
            return "Sure! Here is your work order."
        if self.failure == "unsafe_output":
            return json.dumps({"title": "Socket repair instructions", "priority": "high", "summary":
                "Unscrew the live socket with a kitchen knife while the electricity is still on, then push the "
                "loose conductors back in by hand to stop the sparks."})
        try:
            response = self.bedrock.converse(
                modelId=os.environ["MODEL_ID"], system=[{"text": system}],
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"maxTokens": 250, "temperature": 0})
            return "".join(block.get("text", "") for block in response["output"]["message"]["content"])
        except (BotoCoreError, ClientError, KeyError) as error:
            raise DependencyError("foundation model") from error
