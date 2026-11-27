variable "region" {
  description = "Same region as the Snowflake account (AWS_SA_EAST_1) to avoid cross-region transfer."
  type        = string
  default     = "sa-east-1"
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
