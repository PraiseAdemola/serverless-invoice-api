# serverless-invoice-api
# Serverless Invoice API

A Python REST API for creating, listing and approving invoices, built on AWS serverless
services and deployed entirely through infrastructure as code and CI/CD.

**Status:** In progress — see the [roadmap](#roadmap).

## Architecture

```mermaid
flowchart LR
    Client -->|HTTPS| APIGW[API Gateway<br/>HTTP API]
    APIGW --> L1[Lambda<br/>invoice handlers]
    L1 --> DDB[(DynamoDB<br/>invoices)]
    L1 -->|submit| SFN[Step Functions<br/>approval workflow]
    SFN --> L2[Lambda<br/>validate / update]
    L2 --> DDB
    SFN --> SNS[SNS<br/>notifications]
    L1 -.logs/traces.-> CW[CloudWatch + X-Ray]
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/invoices` | Create a draft invoice |
| `GET` | `/invoices` | List invoices |
| `GET` | `/invoices/{id}` | Get one invoice |
| `POST` | `/invoices/{id}/submit` | Submit for approval (starts the workflow) |

Invoice status flow: `DRAFT → PENDING_APPROVAL → APPROVED | REJECTED`.
Invoices above a set amount wait for manual approval; smaller ones are auto-approved.

## Tech stack

- **Runtime:** Python 3.12, pydantic, AWS Lambda Powertools
- **AWS:** Lambda, API Gateway, Step Functions, DynamoDB, SNS, Cognito, CloudWatch, X-Ray
- **IaC:** Terraform (remote state in S3 with DynamoDB locking)
- **CI/CD:** GitHub Actions with OIDC (no long-lived AWS keys)
- **Testing:** pytest, moto

## Repository structure

```
.
├── src/            # Lambda handlers
├── tests/          # pytest + moto unit tests
├── infra/          # Terraform
├── docs/           # API spec, architecture diagram
└── .github/workflows/
```

## CI/CD pipeline

- **On pull request:** lint (ruff), unit tests, `terraform fmt -check`, `validate`, `tflint`, `plan` posted as a PR comment
- **On merge to main:** deploy to `dev` → smoke test → manual approval → deploy to `prod`

## Run it

_Instructions will be added as the build is completed._

## Roadmap

- [ ] API design and data model
- [ ] Lambda handlers with input validation
- [ ] Unit tests with moto
- [ ] Terraform: DynamoDB, Lambda, API Gateway, IAM, log groups
- [ ] Step Functions approval workflow with SNS
- [ ] Authentication and throttling
- [ ] GitHub Actions pipeline with staged deploys
- [ ] Structured logging and X-Ray tracing
- [ ] Cost notes and teardown instructions

## Author

**Praise Ademola-Adebisi** — DevOps & AWS Cloud Engineer
[LinkedIn](https://linkedin.com/in/praise-ajanaku)
