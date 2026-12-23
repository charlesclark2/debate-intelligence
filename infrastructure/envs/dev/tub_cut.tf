# The tub's cut worker for this environment (ADR-0021, spec v1-e42-t08-the-cut-worker-in-aws): the job
# table, the result bucket, the worker's image repository, role, log and key parameters, and, once
# tub_cut_image_digest names a pushed image, the function. What the tub's own function and TubDeployer
# may do to them is granted in the evidence_search module, from `tub_access` (evidence_search.tf).
#
# This file is character-for-character the same in envs/dev and envs/prod, like every other file in
# these roots except terraform.tfvars and backend.tf.
#
# Applies are operator-run (docs/runbooks/cut-worker.md), never on a Wednesday, and the PM reads each
# plan first. There are no GitHub OIDC roles until v2-e10-t03, so CI never runs plan or apply against
# this root, and neither does an agent session.

module "tub_cut" {
  source = "../../modules/tub_cut"

  name_prefix   = "${var.name_prefix}-${var.environment}-tub-cut"
  environment   = var.environment
  bucket_suffix = var.tub_cut_bucket_suffix

  audit_log_group_name = module.evidence_search.audit_log_group_name

  # Prod's routes in dev too (ADR-0021 (7)): the file config/cut_worker.toml names.
  routing_file = "${path.root}/../../../config/model_routing.prod.yaml"

  image_digest = var.tub_cut_image_digest
}
