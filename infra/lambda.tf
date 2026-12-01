# --- Roles: the API can start and steer the workflow; the step functions can't ---

data "aws_iam_policy_document" "lambda_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "api" {
  name               = "${local.name}-api"
  assume_role_policy = data.aws_iam_policy_document.lambda_trust.json
}

resource "aws_iam_role" "steps" {
  name               = "${local.name}-steps"
  assume_role_policy = data.aws_iam_policy_document.lambda_trust.json
}

resource "aws_iam_role_policy_attachment" "basic" {
  for_each = {
    api   = aws_iam_role.api.name
    steps = aws_iam_role.steps.name
  }
  role       = each.value
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy_attachment" "xray" {
  for_each = {
    api   = aws_iam_role.api.name
    steps = aws_iam_role.steps.name
  }
  role       = each.value
  policy_arn = "arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess"
}

data "aws_iam_policy_document" "api" {
  statement {
    actions = [
      "dynamodb:GetItem",
      "dynamodb:PutItem",
      "dynamodb:UpdateItem",
      "dynamodb:Scan",
    ]
    resources = [aws_dynamodb_table.invoices.arn]
  }
  statement {
    actions   = ["states:StartExecution"]
    resources = [aws_sfn_state_machine.approval.arn]
  }
  statement {
    # Task-token callbacks can't be scoped to one state machine.
    actions   = ["states:SendTaskSuccess", "states:SendTaskFailure"]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "api" {
  name   = "invoice-api"
  role   = aws_iam_role.api.id
  policy = data.aws_iam_policy_document.api.json
}

data "aws_iam_policy_document" "steps" {
  statement {
    actions   = ["dynamodb:GetItem", "dynamodb:UpdateItem"]
    resources = [aws_dynamodb_table.invoices.arn]
  }
}

resource "aws_iam_role_policy" "steps" {
  name   = "invoice-workflow-steps"
  role   = aws_iam_role.steps.id
  policy = data.aws_iam_policy_document.steps.json
}

# --- Functions ----------------------------------------------------------------

locals {
  step_functions = {
    validate      = "workflow.steps.validate"
    "store-token" = "workflow.steps.store_token"
    finalize      = "workflow.steps.finalize"
  }
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${local.name}-api"
  retention_in_days = var.log_retention_days
}

resource "aws_cloudwatch_log_group" "step" {
  for_each          = local.step_functions
  name              = "/aws/lambda/${local.name}-${each.key}"
  retention_in_days = var.log_retention_days
}

# Functions the state machine calls.
resource "aws_lambda_function" "step" {
  for_each = local.step_functions

  function_name    = "${local.name}-${each.key}"
  role             = aws_iam_role.steps.arn
  runtime          = "python3.12"
  architectures    = ["arm64"]
  handler          = each.value
  timeout          = 10
  memory_size      = 256
  filename         = data.archive_file.lambda.output_path
  source_code_hash = data.archive_file.lambda.output_base64sha256

  tracing_config {
    mode = "Active"
  }

  environment {
    variables = {
      TABLE_NAME = aws_dynamodb_table.invoices.name
    }
  }

  depends_on = [aws_cloudwatch_log_group.step]
}

# The HTTP API handler. Kept separate because it needs the state machine ARN,
# and the state machine needs the step functions above.
resource "aws_lambda_function" "api" {
  function_name    = "${local.name}-api"
  role             = aws_iam_role.api.arn
  runtime          = "python3.12"
  architectures    = ["arm64"]
  handler          = "invoices.app.lambda_handler"
  timeout          = 10
  memory_size      = 256
  filename         = data.archive_file.lambda.output_path
  source_code_hash = data.archive_file.lambda.output_base64sha256

  tracing_config {
    mode = "Active"
  }

  environment {
    variables = {
      TABLE_NAME        = aws_dynamodb_table.invoices.name
      STATE_MACHINE_ARN = aws_sfn_state_machine.approval.arn
      # Fault switches for incident drills (see the slo-alerting-runbooks repo). Off by default.
      FAULT_ERROR_RATE = "0"
      FAULT_LATENCY_MS = "0"
    }
  }

  depends_on = [aws_cloudwatch_log_group.api]
}
