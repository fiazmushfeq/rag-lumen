terraform {
  required_version = ">= 1.9"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Partial backend config — no secrets in source.
  # All values are supplied via -backend-config flags in CI (see .github/workflows/cd.yml).
  # To init locally: terraform init -backend-config=backend.hcl (see backend.hcl.example)
  backend "s3" {}
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "rag-kb"
      ManagedBy   = "terraform"
    }
  }
}
