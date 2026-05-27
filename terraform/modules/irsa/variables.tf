variable "cluster_name" {
  description = "EKS cluster name."
  type        = string
}

variable "namespace" {
  description = "Kubernetes namespace the ServiceAccount lives in."
  type        = string
}

variable "service_account_name" {
  description = "Kubernetes ServiceAccount name."
  type        = string
}

variable "oidc_provider_url" {
  description = "OIDC provider URL from the EKS cluster (without https://)."
  type        = string
}

variable "policy_arns" {
  description = "List of IAM policy ARNs to attach to the role."
  type        = list(string)
  default     = []
}
