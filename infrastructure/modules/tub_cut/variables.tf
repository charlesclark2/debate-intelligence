variable "name_prefix" {
  description = <<-EOT
    The cut worker's name in this environment, following ADR-0010's debate-<environment>-<purpose>
    rule: `debate-dev-tub-cut` or `debate-prod-tub-cut` (ADR-0021 (1)). It names the job table, the
    image repository, the function, its log group and role, the parameters, and, with an `s` and the
    suffix, the result bucket.
  EOT
  type        = string

  validation {
    # The deploy script and the tub's grants name the worker by this ending, which is all that tells
    # it from the tub's own function, debate-<env>-tub.
    condition     = can(regex("^[a-z][a-z0-9-]*-tub-cut$", var.name_prefix)) && length(var.name_prefix) <= 41
    error_message = "name_prefix must be lowercase letters, digits and hyphens, at most 41 characters, and end in -tub-cut."
  }

  validation {
    condition     = strcontains(var.name_prefix, "-${var.environment}-")
    error_message = "name_prefix must contain the environment, as in debate-${var.environment}-tub-cut (ADR-0010: debate-<environment>-<purpose>)."
  }
}

variable "environment" {
  description = "Which environment this worker belongs to: dev or prod. ADR-0013 allows no third."
  type        = string

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod (ADR-0013: there is no stage environment)."
  }
}

variable "bucket_suffix" {
  description = "Suffix making the result bucket's name unique in S3's global namespace: the committed constant every bucket here uses."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{4,16}$", var.bucket_suffix))
    error_message = "bucket_suffix must be 4 to 16 lowercase letters and digits."
  }
}

variable "audit_log_group_name" {
  description = "The tub's append-only access audit log (module.evidence_search.audit_log_group_name), which the worker writes `cut-finished` to (ADR-0021 (4))."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9/_.-]+$", var.audit_log_group_name))
    error_message = "audit_log_group_name must be one log group's name, with no wildcard."
  }
}

variable "routing_file" {
  description = <<-EOT
    Path of the model routing file the worker runs, config/model_routing.prod.yaml in dev and prod
    alike (ADR-0021 (7)). The worker's model grant is read from it, so a promotion that moves a route
    shows up in the next plan.
  EOT
  type        = string
}

variable "image_digest" {
  description = <<-EOT
    Digest of the worker image the function is created from, sha256:<64 hex digits>, as
    scripts/tub_cut_deploy.sh prints it. Null, the default, creates everything but the function, so an
    environment can be planned before an image has been pushed. The deploy script moves the function to
    later images and Terraform ignores them, so the value is not changed after the first. Taking it away
    destroys the function.
  EOT
  type        = string
  default     = null

  validation {
    condition     = var.image_digest == null || can(regex("^sha256:[0-9a-f]{64}$", var.image_digest))
    error_message = "image_digest must be an image digest, sha256:<64 hex digits>, never a tag."
  }
}
