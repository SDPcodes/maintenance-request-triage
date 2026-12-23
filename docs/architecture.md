# Architecture

## Model release

```mermaid
flowchart LR
  D[Synthetic data<br/>S3] --> T
  I[Container image<br/>ECR] --> T
  subgraph P[SageMaker Pipeline]
    T[Train] --> E[Evaluate on<br/>held-out test set] --> G{Meets all three<br/>release criteria?}
  end
  G -- No --> F[Pipeline fails<br/>nothing registered]
  G -- Yes --> R[Model Registry<br/>Pending approval]
  R --> H[Person approves<br/>or rejects]
  H -- Approved --> W[GitHub Actions<br/>separate workflow]
  W -- short-lived OIDC token --> C[Check approval, then<br/>CloudFormation deploy]
  C --> S[SageMaker<br/>serverless endpoint]
  S --> V[Verify release version<br/>and a known hazard]
```

## Handling a request

```mermaid
flowchart TD
  U[Maintenance desk<br/>signed request] --> A[API Gateway<br/>IAM authentication]
  A -- unsigned --> X[403]
  A --> L[Lambda: validate and<br/>remove personal details]
  L --> DB[(DynamoDB<br/>saved before any model call)]
  L --> S[SageMaker endpoint<br/>choose the team]
  S --> GI[Bedrock guardrail: input<br/>mask details, block attacks]
  GI --> N[Amazon Nova Lite<br/>draft work order]
  N --> J[Check format and content<br/>one retry]
  J --> GO[Bedrock guardrail: output<br/>block unsafe advice]
  GO --> O[Team, priority<br/>and work order]
  S -. unavailable or low confidence .-> K[Coordinator review]
  GI -. blocked or unavailable .-> K
  N -. unavailable .-> K
  J -. invalid .-> K
  GO -. blocked .-> K
```

Contact details are stored with the request in DynamoDB so the technician can reach the tenant. They are never sent to either model or written to the logs. Records expire after 30 days.
