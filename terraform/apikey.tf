# --- Usage Plan ---
# API keys are managed manually in the AWS Console and linked to this
# usage plan outside of Terraform.

resource "aws_api_gateway_usage_plan" "mcp_plan" {
  name = "${var.function_name}-usage-plan"

  api_stages {
    api_id = aws_api_gateway_rest_api.mcp_api.id
    stage  = aws_api_gateway_stage.v1.stage_name
  }

  throttle_settings {
    rate_limit  = var.throttle_rate_limit
    burst_limit = var.throttle_burst_limit
  }

  quota_settings {
    limit  = var.quota_limit
    period = var.quota_period
  }
}
