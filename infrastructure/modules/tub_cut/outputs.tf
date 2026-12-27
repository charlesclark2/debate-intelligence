output "tub_access" {
  description = <<-EOT
    What ../evidence_search grants on this module's resources: the tub's function on the job table, its
    owner index, the results and the worker, and TubDeployer on the worker's repository and function.
    ARNs built from names, so they are known in a plan and before the function exists.
  EOT
  value = {
    job_table_arn   = local.table_arn
    owner_index_arn = "${local.table_arn}/index/${local.owner_index_name}"
    job_objects_arn = local.job_objects_arn
    function_arn    = local.function_arn
    repository_arn  = local.repository_arn
  }
}

output "job_table_name" {
  description = "The job table."
  value       = aws_dynamodb_table.jobs.name
}

output "owner_index_name" {
  description = "The job table's one index, by owner and then created_at, which v1-e42-t03 and v1-e42-t04 query."
  value       = local.owner_index_name
}

output "result_bucket_name" {
  description = "The bucket holding each finished job's card for seven days."
  value       = aws_s3_bucket.results.bucket
}

output "function_name" {
  description = "The worker's function. Null until image_digest is set."
  value       = one(aws_lambda_function.worker[*].function_name)
}

output "log_group_name" {
  description = "The worker's own log, kept 30 days."
  value       = aws_cloudwatch_log_group.worker.name
}

output "provider_key_parameter_names" {
  description = "The SecureString parameters the coach stores the three provider keys in."
  value       = local.provider_key_names
}
