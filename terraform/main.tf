# ── Remote state from Stratus ─────────────────────────────────────────────────
# Pull VPC ID and EKS cluster outputs rather than recreating infrastructure.
data "terraform_remote_state" "stratus" {
  backend = "s3"
  config = {
    bucket = var.stratus_state_bucket
    key    = var.stratus_state_key
    region = var.aws_region
  }
}

locals {
  cluster_name = data.terraform_remote_state.stratus.outputs.cluster_name
  vpc_id       = data.terraform_remote_state.stratus.outputs.vpc_id
}

# Needed to get the OIDC issuer URL for IRSA trust policies
data "aws_eks_cluster" "cluster" {
  name = local.cluster_name
}

# ── ECR repository ────────────────────────────────────────────────────────────
resource "aws_ecr_repository" "rag_kb" {
  name                 = "rag-kb"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "rag_kb" {
  repository = aws_ecr_repository.rag_kb.name

  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Retain last 10 images"
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 10
      }
      action = { type = "expire" }
    }]
  })
}

# ── IAM policy: Secrets Manager read access ───────────────────────────────────
resource "aws_iam_policy" "rag_kb_secrets" {
  name        = "${local.cluster_name}-rag-kb-secrets"
  description = "Allow rag-kb app pods to read API keys from Secrets Manager via IRSA."

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret",
      ]
      Resource = "arn:aws:secretsmanager:${var.aws_region}:*:secret:rag-kb/*"
    }]
  })
}

# ── IRSA role for the app ─────────────────────────────────────────────────────
module "rag_kb_irsa" {
  source = "./modules/irsa"

  cluster_name         = local.cluster_name
  namespace            = var.namespace
  service_account_name = "rag-kb"
  oidc_provider_url    = data.aws_eks_cluster.cluster.identity[0].oidc[0].issuer
  policy_arns          = [aws_iam_policy.rag_kb_secrets.arn]
}
