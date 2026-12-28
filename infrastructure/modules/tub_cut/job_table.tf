# The job table (ADR-0021 (1) 4): one item a job, under pk = JOB#<job id> and sk = JOB, as
# debate_core.integrations.cut_jobs writes it. v1-e42-t03 adds its spend counters and the coach's
# switch under other keys.
#
# An item holds a student's sentence and username for 90 days (v1-e42-t23). So its TTL is `expires_at`, and there is no
# point-in-time recovery, no stream and no backup, each of which would keep the sentence longer (Q4).

# tflint-ignore: aws_resource_missing_tags
resource "aws_dynamodb_table" "jobs" {
  name         = local.table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "pk"
  range_key    = "sk"

  attribute {
    name = "pk"
    type = "S"
  }

  attribute {
    name = "sk"
    type = "S"
  }

  attribute {
    name = "owner"
    type = "S"
  }

  # A number: milliseconds since 1970, as the store writes it.
  attribute {
    name = "created_at"
    type = "N"
  }

  # The one index (the PM's ruling 4): an owner's jobs, oldest first. Keys only, so no sentence, link or
  # cost is copied into it. Only a job's record carries `owner`, so a counter never appears here. The
  # tub's function queries this index and not the table.
  global_secondary_index {
    name            = local.owner_index_name
    hash_key        = "owner"
    range_key       = "created_at"
    projection_type = "KEYS_ONLY"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }

  point_in_time_recovery {
    enabled = false
  }
}
