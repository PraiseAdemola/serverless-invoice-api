output "api_url" {
  description = "Base URL of the API"
  value       = aws_apigatewayv2_api.http.api_endpoint
}

output "api_id" {
  description = "Used by the slo-alerting-runbooks project"
  value       = aws_apigatewayv2_api.http.id
}

output "api_function_name" {
  value = aws_lambda_function.api.function_name
}

output "state_machine_arn" {
  value = aws_sfn_state_machine.approval.arn
}

output "table_name" {
  value = aws_dynamodb_table.invoices.name
}
