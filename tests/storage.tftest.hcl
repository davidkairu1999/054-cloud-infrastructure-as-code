mock_provider "aws" {}

run "private_defaults" {
  command = apply
  module {
    source = "./modules/private-storage"
  }
  variables {
    bucket_name = "p100-054-mocked-storage"
  }
  assert {
    condition     = aws_s3_bucket_public_access_block.private.block_public_acls && aws_s3_bucket_public_access_block.private.block_public_policy && aws_s3_bucket_public_access_block.private.ignore_public_acls && aws_s3_bucket_public_access_block.private.restrict_public_buckets
    error_message = "Every public access block must be enabled."
  }
  assert {
    condition     = one(aws_s3_bucket_versioning.private.versioning_configuration).status == "Enabled"
    error_message = "Versioning must be enabled."
  }
  assert {
    condition     = one(one(aws_s3_bucket_server_side_encryption_configuration.private.rule).apply_server_side_encryption_by_default).sse_algorithm == "AES256"
    error_message = "Server-side encryption must be configured."
  }
  assert {
    condition     = one(aws_s3_bucket_ownership_controls.private.rule).object_ownership == "BucketOwnerEnforced" && !aws_s3_bucket.private.force_destroy
    error_message = "Ownership must be enforced and force destruction disabled."
  }
}

run "reject_unscoped_name" {
  command = plan
  module {
    source = "./modules/private-storage"
  }
  variables {
    bucket_name = "unrelated-bucket"
  }
  expect_failures = [var.bucket_name]
}
