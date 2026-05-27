variable "aws_region" {
  description = "AWS region for all resources."
  type        = string
  default     = "us-east-1"
}

variable "stratus_state_bucket" {
  description = "S3 bucket holding the Stratus Terraform remote state."
  type        = string
}

variable "stratus_state_key" {
  description = "S3 key for the Stratus Terraform state file."
  type        = string
  default     = "terraform.tfstate"
}

variable "namespace" {
  description = "Kubernetes namespace for rag-kb workloads."
  type        = string
  default     = "rag-kb"
}
