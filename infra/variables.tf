variable "region" {
  description = "Project region. The AWS Free plan SCP denies S3 outside it, so the lake lives here; Snowflake (sa-east-1) reads it cross-region (KB/day, ~$0)."
  type        = string
  default     = "us-east-2"
}

# Filled in P1-T3 from `DESC INTEGRATION s3_int` in Snowflake. Until then the role trusts
# only this AWS account, so nobody outside can assume it.
variable "snowflake_iam_user_arn" {
  description = "STORAGE_AWS_IAM_USER_ARN from Snowflake"
  type        = string
  default     = null
}

variable "snowflake_external_id" {
  description = "STORAGE_AWS_EXTERNAL_ID from Snowflake"
  type        = string
  default     = null
}
