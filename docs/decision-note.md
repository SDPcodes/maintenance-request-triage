# Technical decision note

**Architecture.** The custom model runs on a SageMaker *serverless* endpoint: requests are occasional, and it costs nothing while idle. The trade-off is a slow first call after a quiet period. One Lambda function handles each request in order, so the caller gets one complete answer. Amazon Nova Lite is called through the Asia-Pacific inference profile, which keeps processing in that region. Training and deployment are separate: the SageMaker pipeline can only register a candidate, and the GitHub workflow can only deploy one that a person has approved.

**Registration and release criteria.** Missing an electrical fault is the most harmful error, so it has the strictest limit. A model is registered only if it meets all three on the held-out test set:

| Criterion | Minimum | Reason |
|---|---|---|
| Electrical recall | 0.90 | A missed fault could delay an urgent repair |
| Macro F1 | 0.80 | Every team counts equally, whatever its request volume |
| Lowest recall of any class | 0.70 | Stops a good average from hiding one neglected team |

A person then reviews the evaluation and approves or rejects the version. The data is synthetic, so the test score is optimistic: macro F1 is 0.98 on the test set but 0.87 in cross-validation on differently worded requests, where electrical recall was 0.83. A real rollout would need real, consented requests. This is why low-confidence predictions go to a person and hazard words always set high priority, whatever the model says.

**Foundation model safety.** *Before the call:* local patterns remove contact details, emails, phone numbers, unit numbers, ID and card numbers. The guardrail then masks remaining names and addresses and blocks prompt attacks. *After the call:* the reply must be JSON with exactly three fields within set limits, and contain no personal details, links or repair instructions. The guardrail then checks for unsafe advice. Rejected text is never returned or stored.

**Failure handling.** The request is saved before any model is called. If that save fails, the caller gets a 503 and is told to retry. If the classifier fails, the coordinator chooses the team. If Nova or the guardrail fails, the team is still assigned and the coordinator writes the work order. The guardrail fails closed: without it, Nova is not called. Short timeouts keep the reply within the API's 30-second limit.

**Rollback.** Each registry version keeps its exact image digest, model file and evaluation, so nothing is rebuilt. To roll back:

1. Find the last good version in the registry and check that it is still Approved.
2. Run *Deploy approved model* with that version's ARN. SageMaker keeps the current version serving until the replacement is ready.
3. Verify: the workflow calls the endpoint and fails unless it reports the expected release and labels a known electrical hazard correctly. Then send a signed API request and check `prediction.modelVersion`.
4. Mark the faulty version Rejected so it cannot be deployed again, and record why.
