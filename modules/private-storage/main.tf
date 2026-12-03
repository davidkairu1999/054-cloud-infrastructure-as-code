# MODEL ONLY: this module is exercised exclusively with Terraform mock_provider.
# It is deliberately NOT called by the root infrastructure apply graph.
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.75.0"
    }
  }
}

variable "bucket_name" {
  type = string
  validation {
    condition     = can(regex("^p100-054-[a-z0-9-]{3,40}$", var.bucket_name))
    error_message = "Use the synthetic p100-054- bucket name prefix."
  }
}

resource "aws_s3_bucket" "private" {
  bucket        = var.bucket_name
  force_destroy = false
  tags          = { Project = "054", Purpose = "mocked-learning-only" }
}
resource "aws_s3_bucket_public_access_block" "private" {
  bucket                  = aws_s3_bucket.private.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_server_side_encryption_configuration" "private" {
  bucket = aws_s3_bucket.private.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}
resource "aws_s3_bucket_versioning" "private" {
  bucket = aws_s3_bucket.private.id
  versioning_configuration {
    status = "Enabled"
  }
}
resource "aws_s3_bucket_ownership_controls" "private" {
  bucket = aws_s3_bucket.private.id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}
output "bucket_name" {
  value = aws_s3_bucket.private.bucket
}
