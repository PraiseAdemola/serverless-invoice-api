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
| `POST` | `/invoices/{id}/approve` | Approve an invoice that is waiting for a decision |
| `POST` | `/invoices/{id}/reject` | Reject an invoice that is waiting for a decision |

Invoice status flow: `DRAFT → PENDING_APPROVAL → APPROVED | REJECTED`.
Invoices above a set amount (default 1000) wait up to 7 days for a manual decision; smaller ones are auto-approved.
Full details in [docs/api.md](docs/api.md).

## Tech stack

- **Runtime:** Python 3.12 on arm64, standard library + boto3 only (no packaging step), structured JSON logs
- **AWS:** Lambda, API Gateway (HTTP API), Step Functions, DynamoDB, SNS, CloudWatch, X-Ray
- **IaC:** Terraform (remote state in S3 with DynamoDB locking)
- **CI/CD:** GitHub Actions with OIDC (no long-lived AWS keys)
- **Testing:** pytest, moto

## Repository structure

```
.
├── src/invoices/   # API handler, validation, DynamoDB access
├── src/workflow/   # Step Functions task handlers
├── tests/          # pytest + moto unit tests
├── infra/          # Terraform
├── scripts/        # End-to-end smoke test
├── docs/           # API reference, setup guide
└── .github/workflows/
```

## CI/CD pipeline

- **On pull request:** lint (ruff), unit tests, `terraform fmt -check`, `validate`, `tflint`, and a `plan` shown in the run summary
- **On merge to main:** deploy to `dev` → smoke test → manual approval → deploy to `prod`

## Run it

```bash
make install test                  # run the unit tests
cp infra/backend.hcl.example infra/backend.hcl
make init ENV=dev && make apply ENV=dev
make smoke                         # end-to-end test against the deployed API
```

Full walkthrough, including the one-time AWS and GitHub setup: [docs/SETUP.md](docs/SETUP.md).

## Roadmap

- [x] API design and data model
- [x] Lambda handlers with input validation
- [x] Unit tests with moto
- [x] Terraform: DynamoDB, Lambda, API Gateway, IAM, log groups
- [x] Step Functions approval workflow with SNS
- [x] API throttling
- [x] GitHub Actions pipeline with staged deploys and a prod approval gate
- [x] Structured logging with correlation IDs and X-Ray tracing
- [ ] Deployed and screenshots added
- [ ] Authentication with a Cognito JWT authorizer

## Author

**Praise Ademola-Adebisi** — DevOps & AWS Cloud Engineer
[LinkedIn](https://linkedin.com/in/praise-ajanaku)
