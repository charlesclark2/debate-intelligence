# The result bucket (ADR-0021 (1) 5 and (5)): jobs/<job id>/card.json and card.docx. The worker writes
# them, the tub's function reads them and serves them, and no browser is given an S3 address.
#
# A result is gone within days of its ninetieth day, as long as its job's record is kept
# (v1-e42-t23, the coach's decision of 2026-12-27), every version of it included (Q4). The bucket has
# never kept versions, so S3's expiry erases the object. The versioning setting is written out so that
# somebody turning it on shows up in the next plan, and the rule would still remove an older version a
# day after the object.
#
# Encrypted with S3's own key, not a customer key: neither role then needs a key permission, and
# nothing here outlives its 90 days.

# tflint-ignore: aws_resource_missing_tags
resource "aws_s3_bucket" "results" {
  bucket        = local.bucket_name
  force_destroy = false
}

resource "aws_s3_bucket_public_access_block" "results" {
  bucket = aws_s3_bucket.results.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "results" {
  bucket = aws_s3_bucket.results.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "results" {
  bucket = aws_s3_bucket.results.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "results" {
  bucket = aws_s3_bucket.results.id

  versioning_configuration {
    status = "Disabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "results" {
  bucket = aws_s3_bucket.results.id

  depends_on = [aws_s3_bucket_versioning.results]

  rule {
    id     = "erase-results-after-ninety-days"
    status = "Enabled"

    # Every object in the bucket.
    filter {}

    expiration {
      days = 90
    }

    noncurrent_version_expiration {
      noncurrent_days = 1
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

# No Allow: access comes from the two functions' roles.
resource "aws_s3_bucket_policy" "results" {
  bucket = aws_s3_bucket.results.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "DenyInsecureTransport"
        Effect    = "Deny"
        Principal = { AWS = "*" }
        Action    = "s3:*"
        Resource  = [local.bucket_arn, "${local.bucket_arn}/*"]
        Condition = { Bool = { "aws:SecureTransport" = "false" } }
      },
    ]
  })

  depends_on = [aws_s3_bucket_public_access_block.results]
}
