# Maintenance request triage

A small AWS prototype for an apartment building's maintenance desk. A custom machine learning model decides which team should handle a tenant's request, and Amazon Nova drafts the work order. When either one fails, or its answer cannot be trusted, the request goes to a human coordinator instead of being lost.

Coursework for *Applied AI Deployment*, MSc in Data Science and AI, University of Moratuwa. All data is synthetic, and all personal details in it are made up.

- [Proposal](docs/proposal.md)
- [Architecture](docs/architecture.md)
- [Technical decision note](docs/decision-note.md)
- [Evidence for each marking criterion](docs/evidence/README.md)
- [Demo video (4 minutes)](https://drive.google.com/file/d/1bMlp80QmNeTAfz9OOUE_5TXVZ3RarcKV/view?usp=sharing)

The AWS resources were deleted after the evidence and demo were captured. Follow [Run it on AWS](#run-it-on-aws) to create them again.

## How it works

1. A signed request reaches the API. Unsigned requests get `403`.
2. Personal details are removed from the text, and the request is saved.
3. The SageMaker model picks electrical, plumbing, appliance or general. Low-confidence results go to the coordinator.
4. The Bedrock guardrail masks anything personal that is left and blocks prompt attacks.
5. Nova drafts a work order as JSON. The API checks its format and content, then the guardrail checks it again.
6. The caller gets the team, the priority and the work order, or the reason a person needs to look at it.

## Repository map

| Path | Contents |
|---|---|
| `src/model/` | Training, evaluation and serving code, packaged as one image |
| `src/api/` | The API: redaction, model calls, output validation and fallbacks |
| `pipeline/` | SageMaker pipeline definition, release criteria and the local gate |
| `infra/` | CloudFormation templates |
| `.github/workflows/` | `ci.yml` runs the tests. `deploy-approved.yml` deploys an approved model |
| `data/`, `events/` | Synthetic training and test data, and sample API requests |
| `scripts/` | Commands used below |

## Run it locally

You need Docker and Python 3. These commands make no AWS calls.

```bash
bash scripts/test.sh                                              # all tests
bash scripts/local-pipeline.sh good data/train.csv                # passes the gate
bash scripts/local-pipeline.sh bad data/train_mislabelled.csv     # rejected by the gate, exits 1
```

## Run it on AWS

You also need AWS CLI 2.32 or later, the GitHub CLI, and an AWS account on the free plan. Everything runs in `ap-south-1`.

```bash
aws login --profile adl --region ap-south-1
cp .env.example .env      # then set EXPECTED_ACCOUNT_ID
```

Every script stops before changing anything if you are in a different account, or if the account is not on an active free plan.

1. **Train, evaluate and register:** `bash scripts/run-pipeline.sh v1`
2. **Deploy the API:** `bash scripts/deploy-api.sh`
3. **Connect GitHub, once:** `bash scripts/setup-github.sh OWNER/REPO`
4. **Approve the model:** in the SageMaker console, or with the command below after reading the evaluation.
   ```bash
   aws sagemaker update-model-package --region ap-south-1 --model-package-arn ARN \
     --model-approval-status Approved --approval-description "Why it is suitable"
   ```
5. **Deploy the model:** GitHub → Actions → *Deploy approved model* → Run workflow, and enter the ARN.
6. **Send a request:** `bash scripts/call-api.sh events/request-normal.json`

### Demonstrate failures

```bash
bash scripts/call-api.sh events/request-normal.json --unsigned    # 403
bash scripts/call-api.sh events/request-injection.json            # blocked before the model
bash scripts/check-guardrail.sh                                   # what each privacy layer removes
bash scripts/deploy-api.sh foundation_model_down                  # also: classifier_down, invalid_output, unsafe_output
bash scripts/call-api.sh events/request-hazard.json
bash scripts/deploy-api.sh                                        # back to normal
```

### Clean up

`bash scripts/teardown.sh` deletes everything this project created, after asking for confirmation.

## Reused code and my own work

Two workshop repositories by Ravindu Nirmal Fernando (MIT licence) were the starting point:
[sagemaker-ai-signal-to-action-workshop](https://github.com/rav94/sagemaker-ai-signal-to-action-workshop) and
[ai-signal-insight-action-workshop](https://github.com/rav94/ai-signal-insight-action-workshop).

| Adapted from the workshops | Changed or added in this project |
|---|---|
| Pipeline shape: train, evaluate, condition, register | Three release criteria, runtime parameters, one shared image, and a local gate that reads the pipeline's own conditions |
| `serve.py` HTTP server, `requirements.txt`, image publishing flags | New dataset, labels, model settings and request contract |
| Approval check and GitHub sign-in without stored keys | Serverless endpoint, separate training and test data, rollback by redeploying an earlier version |
| Bedrock Converse with a guardrail | Two-layer privacy, unsafe-repair topic, strict output contract, output re-check, hazard rule, fallbacks, and an IAM-authenticated API |
| | Free-plan account check, tests, failure simulation and teardown |

AI assistance: this project was built with help from Claude Code, an AI coding assistant.
