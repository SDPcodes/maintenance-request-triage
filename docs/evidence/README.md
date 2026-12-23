# Evidence

| Criterion | Evidence |
|---|---|
| Automated cloud ML pipeline | [v1 run: every step and the evaluation](pipeline/v1-registered.json) |
| Registration gate and failure test | [Local failing-model test](pipeline/local-failing-model-test.txt) · [Same model rejected in the cloud](pipeline/v2-mislabelled-rejected.json) |
| Registry, versioning and approval | [Version 1 waiting for approval](registry/v1-pending.json) |
| Separate CI/CD deployment | [Unapproved model blocked](deployment/unapproved-model-blocked.txt) · [workflow run](https://github.com/SDPcodes/maintenance-request-triage/actions/runs/51245805119) |
| Privacy and output safety | [What each layer removes, and unsafe advice blocked](privacy/redaction-and-guardrail.txt) |

Still to be added after approval: approved version, successful deployment, authenticated inference and API responses.
