variable "aws_region" {
  description = "AWS region to deploy the IAM resources"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Prefix used for naming all created IAM resources"
  type        = string
  default     = "bedrock-prompt-cache-demo"
}
