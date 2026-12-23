# Evidence

| Criterion | Evidence |
|---|---|
| Automated cloud ML pipeline | [v1 run: every step and the evaluation](pipeline/v1-registered.json) · [Training job in AWS](screenshots/01-training-job.png) |
| Registration gate and failure test | [Local failing-model test](pipeline/local-failing-model-test.txt) · [Same model rejected in the cloud](pipeline/v2-mislabelled-rejected.json) |
| Registry, versioning and approval | [Version 1 waiting for approval](registry/v1-pending.json) · [Version 1 approved, with the reason](registry/v1-approved.json) |
| Separate CI/CD deployment | [Unapproved model blocked](deployment/unapproved-model-blocked.txt) ([workflow run](https://github.com/SDPcodes/maintenance-request-triage/actions/runs/51245805119)) · [Approved model deployed](deployment/v1-deployed.txt) ([workflow run](https://github.com/SDPcodes/maintenance-request-triage/actions/runs/51255880689)) |
| Authenticated inference and deployed model verification | [Endpoint verified as v1](deployment/v1-deployed.txt) · [Unsigned request refused](api/01-unsigned.txt) · [Signed request served by v1](api/02-normal.txt) · [Endpoint in AWS](screenshots/02-endpoint.png) |
| Rollback strategy | [Decision note, Rollback section](../decision-note.md) (explained, not performed live) |
| Foundation model integration | [Work order drafted by Amazon Nova](api/02-normal.txt) · [Hazard request](api/04-hazard.txt) |
| Output validation | [Invalid model output discarded](api/09-simulated-invalid_output.txt) · [Invalid request refused](api/06-invalid-request.txt) |
| Personal data protection | [Details removed from a live request](api/03-personal-details.txt) · [What each layer removes](privacy/redaction-and-guardrail.txt) |
| Output safety and guardrails | [Unsafe output blocked](api/10-simulated-unsafe_output.txt) · [Prompt injection blocked](api/05-prompt-injection.txt) · [Guardrail content filters in AWS](screenshots/03-guardrail.png) |
| Safe dependency failure handling | [Classifier unavailable](api/07-simulated-classifier_down.txt) · [Foundation model unavailable](api/08-simulated-foundation_model_down.txt) |
| AWS resources | [All five CloudFormation stacks](screenshots/04-stacks.png), deleted after the demo was recorded |
| Architecture diagram | [Model release and request flow](../architecture.md) |
| Setup and execution instructions | [README](../../README.md) |
| Demonstration | [Demo video](https://drive.google.com/file/d/1bMlp80QmNeTAfz9OOUE_5TXVZ3RarcKV/view?usp=sharing) |

Files named `simulated` were captured from the live API with a failure switched on using `scripts/deploy-api.sh`. The other API files are ordinary live calls.
