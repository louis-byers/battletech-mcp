# Sarna MCP — AWS Lambda Deployment

## Prerequisites

- AWS CLI configured with appropriate credentials
- Terraform >= 1.5
- Python 3.13
- zip (for packaging)

## Build

```bash
pip install -e '.[dev]'
bash scripts/build_lambda.sh
```

This produces `dist/lambda.zip` containing the server and all dependencies.

## Deploy

```bash
cd terraform
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

Terraform creates:
- Lambda function running the MCP server
- API Gateway (REST API) with a `/mcp` POST endpoint
- Usage plan with throttle and quota limits
- ACM certificate + Route53 records for the custom domain
- IAM execution role with CloudWatch Logs access

## Create an API Key

API keys are managed in the AWS Console (not Terraform):

1. Go to **API Gateway > API Keys > Create API Key**
2. Name it and click **Save**
3. Click **Add to Usage Plan** and select the usage plan output by Terraform:
   ```bash
   terraform output usage_plan_id
   ```
4. Copy the API key value for use in requests

## Get Endpoint URLs

```bash
# Default API Gateway URL
terraform output api_endpoint

# Custom domain URL (if DNS has propagated)
terraform output api_custom_endpoint
```

## Smoke Test

```bash
bash scripts/smoke_test_lambda.sh <api_url> <api_key>
```

Example:

```bash
bash scripts/smoke_test_lambda.sh \
  "https://sarna.demos.codebyers.com/mcp" \
  "your-api-key-here"
```

## Teardown

```bash
cd terraform
terraform destroy
```

Note: manually created API keys are not managed by Terraform and must be deleted separately in the AWS Console if desired.
