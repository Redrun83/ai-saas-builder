terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "eu-central-1"
}

resource "aws_s3_bucket" "evidence" {
  bucket        = replace("compliance-evidence-${random_id.suffix.hex}", "_", "-")
  force_destroy = true
  tags = {
    Name        = "compliance-evidence"
    Environment = "dev"
  }
}

resource "random_id" "suffix" {
  byte_length = 4
}
