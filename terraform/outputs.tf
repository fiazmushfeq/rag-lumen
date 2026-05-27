output "ecr_repository_url" {
  description = "ECR repository URL for the rag-kb image."
  value       = aws_ecr_repository.rag_kb.repository_url
}

output "irsa_role_arn" {
  description = "IAM role ARN for the rag-kb Kubernetes ServiceAccount (IRSA)."
  value       = module.rag_kb_irsa.role_arn
}

output "cluster_name" {
  description = "EKS cluster name (sourced from Stratus remote state)."
  value       = local.cluster_name
}
