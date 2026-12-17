terraform {
  required_version = ">= 1.7"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

provider "aws" {
  region = var.region
}

variable "region" {
  type    = string
  default = "eu-north-1"
}

variable "email_address" {
  description = "New jobs are emailed from this address to itself. AWS sends it a confirmation link first."
  type        = string
}

variable "schedule" {
  description = "How often the job boards are checked."
  type        = string
  default     = "rate(1 hour)"
}

locals {
  name   = "job-radar"
  bundle = "${path.module}/lambda.zip"

  functions = {
    api     = { handler = "api.handler", timeout = 29 }
    scanner = { handler = "scanner.handler", timeout = 120 }
  }

  routes = [
    "GET /api/state",
    "POST /api/companies",
    "DELETE /api/companies/{id}",
    "POST /api/jobs/{id}/status",
    "PUT /api/filters",
    "POST /api/scan",
    "GET /api/email-preview",
  ]
}

# Storage: companies, jobs and filters. Closed jobs are removed some time after they expire.
resource "aws_dynamodb_table" "radar" {
  name         = local.name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "kind"
  range_key    = "id"

  attribute {
    name = "kind"
    type = "S"
  }

  attribute {
    name = "id"
    type = "S"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }
}

resource "aws_sesv2_email_identity" "user" {
  email_identity = var.email_address
}

# The panel asks for this key. AWS Lambda only gets its hash.
resource "random_password" "access_key" {
  length  = 32
  special = false
}

# Permissions: read and write the table, email the user, and write logs.
resource "aws_iam_role" "lambda" {
  name = local.name

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "lambda" {
  name = local.name
  role = aws_iam_role.lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:BatchWriteItem",
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:Query",
          "dynamodb:UpdateItem",
        ]
        Resource = aws_dynamodb_table.radar.arn
      },
      {
        Effect   = "Allow"
        Action   = "ses:SendEmail"
        Resource = aws_sesv2_email_identity.user.arn
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = [for group in aws_cloudwatch_log_group.lambda : "${group.arn}:*"]
      },
    ]
  })
}

resource "aws_cloudwatch_log_group" "lambda" {
  for_each = local.functions

  name              = "/aws/lambda/${local.name}-${each.key}"
  retention_in_days = 7
}

resource "aws_lambda_function" "app" {
  for_each = local.functions

  function_name    = "${local.name}-${each.key}"
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.13"
  architectures    = ["arm64"]
  handler          = each.value.handler
  filename         = local.bundle
  source_code_hash = filebase64sha256(local.bundle)
  memory_size      = 512
  timeout          = each.value.timeout

  environment {
    variables = {
      TABLE_NAME        = aws_dynamodb_table.radar.name
      EMAIL_ADDRESS     = var.email_address
      ACCESS_KEY_SHA256 = sha256(random_password.access_key.result)
    }
  }

  depends_on = [aws_cloudwatch_log_group.lambda]
}

# Schedule: start the scanner regularly.
resource "aws_iam_role" "scheduler" {
  name = "${local.name}-scheduler"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "scheduler.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "scheduler" {
  name = "${local.name}-scheduler"
  role = aws_iam_role.scheduler.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "lambda:InvokeFunction"
      Resource = aws_lambda_function.app["scanner"].arn
    }]
  })
}

resource "aws_scheduler_schedule" "scan" {
  name                = local.name
  schedule_expression = var.schedule

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = aws_lambda_function.app["scanner"].arn
    role_arn = aws_iam_role.scheduler.arn
  }
}

# API: API Gateway passes each listed route to the api function.
resource "aws_apigatewayv2_api" "http" {
  name          = local.name
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "api" {
  api_id                 = aws_apigatewayv2_api.http.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.app["api"].invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "api" {
  for_each = toset(local.routes)

  api_id    = aws_apigatewayv2_api.http.id
  route_key = each.value
  target    = "integrations/${aws_apigatewayv2_integration.api.id}"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.http.id
  name        = "$default"
  auto_deploy = true

  default_route_settings {
    throttling_rate_limit  = 5
    throttling_burst_limit = 10
  }
}

resource "aws_lambda_permission" "api" {
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.app["api"].function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http.execution_arn}/*/*"
}

output "url" {
  value = "https://${aws_cloudfront_distribution.panel.domain_name}"
}

output "bucket" {
  value = aws_s3_bucket.panel.bucket
}

output "access_key" {
  value     = random_password.access_key.result
  sensitive = true
}
