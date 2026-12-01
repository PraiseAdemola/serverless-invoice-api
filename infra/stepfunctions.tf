resource "aws_iam_role" "sfn" {
  name = "${local.name}-sfn"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "states.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

data "aws_iam_policy_document" "sfn" {
  statement {
    actions = ["lambda:InvokeFunction"]
    resources = [
      aws_lambda_function.step["validate"].arn,
      aws_lambda_function.step["store-token"].arn,
      aws_lambda_function.step["finalize"].arn,
    ]
  }
  statement {
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.decisions.arn]
  }
  statement {
    actions = [
      "xray:PutTraceSegments",
      "xray:PutTelemetryRecords",
      "xray:GetSamplingRules",
      "xray:GetSamplingTargets",
    ]
    resources = ["*"]
  }
  statement {
    # Required by Step Functions to deliver execution logs to CloudWatch.
    actions = [
      "logs:CreateLogDelivery",
      "logs:GetLogDelivery",
      "logs:UpdateLogDelivery",
      "logs:DeleteLogDelivery",
      "logs:ListLogDeliveries",
      "logs:PutResourcePolicy",
      "logs:DescribeResourcePolicies",
      "logs:DescribeLogGroups",
    ]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "sfn" {
  name   = "approval-workflow"
  role   = aws_iam_role.sfn.id
  policy = data.aws_iam_policy_document.sfn.json
}

resource "aws_cloudwatch_log_group" "sfn" {
  name              = "/aws/vendedlogs/states/${local.name}-approval"
  retention_in_days = var.log_retention_days
}

resource "aws_sfn_state_machine" "approval" {
  name     = "${local.name}-approval"
  role_arn = aws_iam_role.sfn.arn

  definition = jsonencode({
    Comment = "Invoice approval: auto-approve small invoices, wait for a person on large ones."
    StartAt = "Validate"
    States = {
      Validate = {
        Type     = "Task"
        Resource = aws_lambda_function.step["validate"].arn
        Retry = [{
          ErrorEquals     = ["Lambda.ServiceException", "Lambda.TooManyRequestsException"]
          IntervalSeconds = 2
          MaxAttempts     = 3
          BackoffRate     = 2
        }]
        Next = "NeedsApproval"
      }
      NeedsApproval = {
        Type = "Choice"
        Choices = [{
          Variable           = "$.amount"
          NumericGreaterThan = var.approval_threshold
          Next               = "WaitForApproval"
        }]
        Default = "AutoApprove"
      }
      AutoApprove = {
        Type       = "Pass"
        Result     = { decision = "APPROVED" }
        ResultPath = "$.approval"
        Next       = "Finalize"
      }
      WaitForApproval = {
        Type     = "Task"
        Resource = "arn:aws:states:::lambda:invoke.waitForTaskToken"
        Parameters = {
          FunctionName = aws_lambda_function.step["store-token"].arn
          Payload = {
            "invoice_id.$" = "$.invoice_id"
            "task_token.$" = "$$.Task.Token"
          }
        }
        ResultPath     = "$.approval"
        TimeoutSeconds = 604800 # 7 days
        Catch = [{
          ErrorEquals = ["States.Timeout"]
          ResultPath  = "$.error"
          Next        = "ExpireRequest"
        }]
        Next = "Finalize"
      }
      ExpireRequest = {
        Type       = "Pass"
        Result     = { decision = "REJECTED" }
        ResultPath = "$.approval"
        Next       = "Finalize"
      }
      Finalize = {
        Type     = "Task"
        Resource = aws_lambda_function.step["finalize"].arn
        Parameters = {
          "invoice_id.$" = "$.invoice_id"
          "decision.$"   = "$.approval.decision"
        }
        ResultPath = "$.final"
        Next       = "Notify"
      }
      Notify = {
        Type     = "Task"
        Resource = "arn:aws:states:::sns:publish"
        Parameters = {
          TopicArn    = aws_sns_topic.decisions.arn
          "Subject.$" = "States.Format('Invoice {}', $.approval.decision)"
          "Message.$" = "States.Format('Invoice {} for {} {} ({}) was {}.', $.invoice_id, $.currency, $.amount, $.customer_name, $.approval.decision)"
        }
        End = true
      }
    }
  })

  logging_configuration {
    log_destination        = "${aws_cloudwatch_log_group.sfn.arn}:*"
    include_execution_data = false
    level                  = "ERROR"
  }

  tracing_configuration {
    enabled = true
  }
}
