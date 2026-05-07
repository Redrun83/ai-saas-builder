resource "aws_s3_bucket" "evidence" {
  bucket        = "${terraform.workspace}-compliance-evidence-${random_id.suffix.hex}"
  force_destroy = true
  tags = {
    Name        = "compliance-evidence"
    Environment = terraform.workspace
    ManagedBy   = "terraform"
  }
}

resource "random_id" "suffix" {
  byte_length = 4
}
