data "aws_caller_identity" "current" {}

resource "random_id" "suffix" {
  byte_length = 3
}

# ---------- S3 data lake (bronze landing zone) ----------
resource "aws_s3_bucket" "lake" {
  bucket = "chile-fx-medallion-${random_id.suffix.hex}"
}

resource "aws_s3_bucket_public_access_block" "lake" {
  bucket                  = aws_s3_bucket.lake.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "lake" {
  bucket = aws_s3_bucket.lake.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "lake" {
  bucket = aws_s3_bucket.lake.id
  rule {
    id     = "expire-bronze-90d"
    status = "Enabled"
    filter { prefix = "bronze/" }
    expiration { days = 90 }
  }
}

# ---------- IAM role Snowflake assumes to read bronze/ ----------
locals {
  snowflake_ready = var.snowflake_iam_user_arn != null && var.snowflake_external_id != null
}

data "aws_iam_policy_document" "snowflake_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = [local.snowflake_ready ? var.snowflake_iam_user_arn : "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root"]
    }
    dynamic "condition" {
      for_each = local.snowflake_ready ? [1] : []
      content {
        test     = "StringEquals"
        variable = "sts:ExternalId"
        values   = [var.snowflake_external_id]
      }
    }
  }
}

resource "aws_iam_role" "snowflake_reader" {
  name               = "snowflake-s3-reader"
  assume_role_policy = data.aws_iam_policy_document.snowflake_trust.json
}

data "aws_iam_policy_document" "snowflake_read" {
  statement {
    actions   = ["s3:GetObject", "s3:GetObjectVersion"]
    resources = ["${aws_s3_bucket.lake.arn}/bronze/*"]
  }
  statement {
    actions   = ["s3:ListBucket", "s3:GetBucketLocation"]
    resources = [aws_s3_bucket.lake.arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["bronze/*"]
    }
  }
}

resource "aws_iam_role_policy" "snowflake_read" {
  name   = "read-bronze"
  role   = aws_iam_role.snowflake_reader.id
  policy = data.aws_iam_policy_document.snowflake_read.json
}
