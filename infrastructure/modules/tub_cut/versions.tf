terraform {
  # 1.11 and not the 1.10 the other modules take: the provider keys' parameters are written with a
  # write-only argument (parameters.tf), which 1.11 introduced.
  required_version = ">= 1.11.0, < 2.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.100"
    }
  }
}
