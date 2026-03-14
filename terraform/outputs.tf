output "lambda_function_arn" {
  description = "ARN of the Lambda function"
  value       = aws_lambda_function.mcp_server.arn
}

output "lambda_function_name" {
  description = "Name of the Lambda function"
  value       = aws_lambda_function.mcp_server.function_name
}

output "api_endpoint" {
  description = "API Gateway invoke URL (default, before custom domain)"
  value       = "https://${aws_api_gateway_rest_api.mcp_api.id}.execute-api.${var.aws_region}.amazonaws.com/v1/mcp"
}

output "api_custom_endpoint" {
  description = "Custom domain endpoint for the MCP server"
  value       = "https://${var.domain_name}/mcp"
}
