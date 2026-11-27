output "bucket_name" {
  value = aws_s3_bucket.lake.bucket
}

output "snowflake_role_arn" {
  description = "Use as STORAGE_AWS_ROLE_ARN in the Snowflake storage integration (P1-T3)."
  value       = aws_iam_role.snowflake_reader.arn
}
