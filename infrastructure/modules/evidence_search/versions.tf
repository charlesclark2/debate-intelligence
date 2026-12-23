terraform {
  # 1.11 and not the 1.10 most modules take: the cookie keys' parameter is written with a write-only
  # argument (parameters.tf), which 1.11 introduced. The floor also covers what this module's own
  # tests need, `terraform test` with `mock_provider`, which lets them run with no AWS credentials
  # and no network.
  required_version = ">= 1.11.0, < 2.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.100"
    }
  }
}
