variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-west-2"
}

variable "function_name" {
  description = "Name of the Lambda function"
  type        = string
  default     = "sarna-mcp-server"
}

variable "lambda_memory_size" {
  description = "Lambda function memory in MB"
  type        = number
  default     = 128
}

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 30
}

variable "lambda_zip_path" {
  description = "Path to the Lambda deployment zip"
  type        = string
  default     = "../dist/lambda.zip"
}

variable "domain_name" {
  description = "Custom domain name for the API Gateway (e.g. sarna.demos.codebyers.com)"
  type        = string
  default     = "sarna.demos.codebyers.com"
}

variable "hosted_zone_name" {
  description = "Existing Route53 hosted zone name (e.g. demos.codebyers.com). Must already exist."
  type        = string
  default     = "demos.codebyers.com"
}
