resource "aws_ecr_repository" "backend" {
  name = "compliance-backend"
}

resource "aws_ecr_repository" "frontend" {
  name = "compliance-frontend"
}
