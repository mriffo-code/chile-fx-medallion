terraform {
  required_version = ">= 1.6"
  required_providers {
    aws    = { source = "hashicorp/aws", version = "~> 6.0" }
    random = { source = "hashicorp/random", version = "~> 3.6" }
  }
}

provider "aws" {
  region = var.region # credentials come from `aws login` (default profile); never hardcoded
  default_tags {
    tags = { project = "chile-fx-medallion", managed_by = "terraform" }
  }
}
