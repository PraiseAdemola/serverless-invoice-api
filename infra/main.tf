locals {
  name = "invoice-api-${var.environment}"
}

# --- Data ---------------------------------------------------------------------

resource "aws_dynamodb_table" "invoices" {
  name         = local.name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "invoice_id"

  attribute {
    name = "invoice_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = var.environment == "prod"
  }

  server_side_encryption {
    enabled = true
  }
}

# --- Notifications ------------------------------------------------------------

resource "aws_sns_topic" "decisions" {
  name = "${local.name}-decisions"
}

resource "aws_sns_topic_subscription" "email" {
  count     = var.alert_email == "" ? 0 : 1
  topic_arn = aws_sns_topic.decisions.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# --- Lambda package (one zip, several handlers) -------------------------------

data "archive_file" "lambda" {
  type        = "zip"
  source_dir  = "${path.module}/../src"
  output_path = "${path.module}/build/lambda.zip"
  excludes    = ["**/__pycache__/**"]
}
