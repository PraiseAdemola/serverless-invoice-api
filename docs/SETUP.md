# Setup and deployment

## 1. One-time AWS setup

Apply the [aws-bootstrap](https://github.com/PraiseAdemola/aws-bootstrap) stack once.
It creates the Terraform state bucket, the lock table and this repo's GitHub deploy role.

Then in this repo, go to **Settings → Secrets and variables → Actions → Variables** and add
`AWS_ROLE_ARN`, `AWS_REGION`, `TF_STATE_BUCKET`, `TF_LOCK_TABLE` and `ALERT_EMAIL`.

Go to **Settings → Environments**, create `dev` and `prod`, and on `prod` add yourself as a
**required reviewer**. That is the manual approval gate before production.

## 2. Run the tests locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
make install
make lint test
```

## 3. Deploy

**Through the pipeline (the normal way):** open a pull request. CI runs lint, tests,
`terraform fmt`, `validate`, `tflint` and a `plan` (shown in the run summary).
Merge it, and the deploy workflow applies to dev, runs the smoke test, then waits for
your approval before prod.

**From your laptop (first time, or for debugging):**

```bash
cp infra/backend.hcl.example infra/backend.hcl     # put your bucket name in it
make init ENV=dev
make apply ENV=dev
make smoke
```

## 4. Try it

```bash
API=$(make -s url)

# Small invoice: auto-approved
ID=$(curl -s -X POST "$API/invoices" -H 'Content-Type: application/json' \
  -d '{"customer_name":"Acme Ltd","amount":200}' | python -c "import sys,json;print(json.load(sys.stdin)['invoice_id'])")
curl -s -X POST "$API/invoices/$ID/submit"
sleep 5 && curl -s "$API/invoices/$ID"

# Large invoice: waits for you
ID=$(curl -s -X POST "$API/invoices" -H 'Content-Type: application/json' \
  -d '{"customer_name":"Big Corp","amount":5000}' | python -c "import sys,json;print(json.load(sys.stdin)['invoice_id'])")
curl -s -X POST "$API/invoices/$ID/submit"
curl -s -X POST "$API/invoices/$ID/approve"
```

Open **Step Functions** in the console to watch the large invoice pause at
`WaitForApproval`, then continue when you approve. If you set `ALERT_EMAIL`,
confirm the SNS subscription email to get a message for each decision.

## 5. What to screenshot for the README

- The Step Functions graph of an execution paused at `WaitForApproval`
- A green pipeline run with the prod approval step
- An X-Ray trace map showing API Gateway → Lambda → DynamoDB / Step Functions
- A CloudWatch Logs Insights query filtering by `correlation_id`

## 6. Tear down

```bash
make destroy ENV=prod
make destroy ENV=dev
```

## Cost

At portfolio traffic levels this sits inside the AWS free tier or costs cents per month:
Lambda, API Gateway HTTP APIs, DynamoDB on-demand, Step Functions standard workflows
and SNS are all billed per request. CloudWatch log retention is set to 14 days.
