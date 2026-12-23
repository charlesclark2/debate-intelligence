variable "aws_region" {
  description = "Region for every resource in this root. ADR-0010 pins this to us-east-1."
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = <<-EOT
    Which environment this root is: dev or prod. Set in terraform.tfvars beside this file, and
    checked against the directory name in main.tf, because in a single-account setup (ADR-0010)
    this value is half of what keeps prod resources apart from dev ones.
  EOT
  type        = string

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod (ADR-0013: there is no stage environment)."
  }
}

variable "project" {
  description = "Project tag applied to every resource in this root."
  type        = string
  default     = "debate-intelligence"
}

variable "owner" {
  description = <<-EOT
    Owner tag: the email of the adult maintainer accountable for these resources. Not committed;
    supply it through a gitignored owner.auto.tfvars beside this file or TF_VAR_owner.
  EOT
  type        = string
}

variable "cost_center" {
  description = "CostCenter tag, used to separate this project's spend from others in the account."
  type        = string
  default     = "debate-intelligence"
}

# --- The public team website (v1-e36-t02-site-hosting, ADR-0012) -----------------------------
#
# Identical in both roots; the values are in each root's terraform.tfvars.

variable "name_prefix" {
  description = "Short prefix for resource names. ADR-0010 requires debate-<environment>-<purpose> so that IAM policies can separate environments by name and not only by tag."
  type        = string
  default     = "debate"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,20}$", var.name_prefix))
    error_message = "name_prefix must be lowercase letters, digits and hyphens, 2-21 characters."
  }
}

variable "site_bucket_suffix" {
  description = <<-EOT
    Suffix making the site bucket name unique in S3's global namespace. The same committed
    constant the state buckets use (v1-e29-t02), so the runbook and the deploy script can name the
    bucket without reading state.
  EOT
  type        = string
  default     = "a7508de8"
}

variable "site_domain_names" {
  description = <<-EOT
    The names this environment's site answers on: dev.wfbdebate.com in dev, wfbdebate.com and
    www.wfbdebate.com in prod. Empty serves the site on its *.cloudfront.net domain and requests
    no certificate, which is the escape hatch for applying while DNS is still settling:
    `terraform apply -var 'site_domain_names=[]'`.
  EOT
  type        = list(string)
  default     = []
}

variable "site_canonical_domain_name" {
  description = "The one name the site really answers on; every other name 301s to it. Null uses the first of site_domain_names."
  type        = string
  default     = null
}

variable "site_dns_zone_name" {
  description = "Name of the existing Route 53 hosted zone holding site_domain_names, for example wfbdebate.com. The zone is read, never created. Null leaves the DNS records to the operator."
  type        = string
  default     = null
}

variable "site_noindex" {
  description = "Send `X-Robots-Tag: noindex, nofollow` from the edge. True in dev, where the preview must never appear in search results; false in prod."
  type        = bool
  default     = false
}

variable "redirect_domain_names" {
  description = "Names that exist only to 301 to the canonical site host: wfbdebate.org and www.wfbdebate.org in prod, empty in dev."
  type        = list(string)
  default     = []
}

variable "redirect_dns_zone_name" {
  description = "Name of the existing Route 53 hosted zone holding redirect_domain_names, for example wfbdebate.org. Read, never created."
  type        = string
  default     = null
}

variable "site_publisher_user_names" {
  description = <<-EOT
    Identity Center user names assigned this environment's SitePublisher permission set — adult
    maintainers only, never students. Supplied through the gitignored owner.auto.tfvars, because
    these are people's names and the repository is public.
  EOT
  type        = list(string)
  default     = []
}

# --- The evidence store (v1-e29-t03-evidence-buckets, ADR-0003) -------------------------------
#
# Identical in both roots; the values are in each root's terraform.tfvars and, for the user names,
# in the gitignored owner.auto.tfvars.

variable "evidence_bucket_suffix" {
  description = <<-EOT
    Suffix making the evidence bucket name unique in S3's global namespace. The same committed
    constant the state and site buckets use, so the runbook, a removal and `debate-research store`
    can name the bucket without reading Terraform state.
  EOT
  type        = string
  default     = "a7508de8"
}

variable "evidence_noncurrent_version_retention_days" {
  description = <<-EOT
    How long a superseded object version is kept in this environment's evidence bucket before it
    expires: 365 in prod, 30 in dev. Versioning is the recovery path for a bad publish, and this
    is how long that path stays open. Current versions are never expired (except under exports/).
  EOT
  type        = number
  default     = 365
}

variable "evidence_additional_reader_principal_arns" {
  description = <<-EOT
    Extra IAM principals granted read and presign access to this environment's evidence: the V2
    worker and API roles, once they exist. Empty in V1. They get GetObject, GetObjectVersion,
    ListBucket and kms:Decrypt — never write, never delete, never KMS admin.
  EOT
  type        = list(string)
  default     = []
}

variable "evidence_operator_user_names" {
  description = <<-EOT
    Identity Center user names assigned this environment's EvidenceOperator permission set, which
    is what the operator and `debate-research store sync|ls|get` publish evidence with — adult
    maintainers only, never students. Supplied through the gitignored owner.auto.tfvars, because
    these are people's names and the repository is public.
  EOT
  type        = list(string)
  default     = []
}

variable "evidence_removal_user_names" {
  description = <<-EOT
    Identity Center user names assigned this environment's EvidenceRemoval permission set, the
    only credential that can delete evidence and its noncurrent versions. One person, enforced by
    a validation in the module: a takedown is irreversible.
  EOT
  type        = list(string)
  default     = []
}

# --- The student evidence search pilot (v1-e39-t04-pilot-infrastructure, ADR-0019) ---------------
#
# Identical in both roots; the host is in each root's terraform.tfvars and the people in the
# gitignored owner.auto.tfvars.

variable "evidence_search_host" {
  description = "The host students open: tub.dev.wfbdebate.com in dev, tub.wfbdebate.com in prod (ADR-0019 (a) 6). The login host is auth. in front of it."
  type        = string
}

variable "evidence_search_dns_zone_name" {
  description = "Name of the existing Route 53 hosted zone holding evidence_search_host. Read, never created."
  type        = string
  default     = "wfbdebate.com"
}

variable "evidence_search_budget_emails" {
  description = <<-EOT
    Where the pilot's $10 budget alarm writes. Supplied through the gitignored owner.auto.tfvars
    and never committed; empty sends it to the Owner address.
  EOT
  type        = list(string)
  default     = []
}

variable "evidence_search_deployer_user_names" {
  description = <<-EOT
    Identity Center user names assigned this environment's TubDeployer permission set, which
    scripts/tub_deploy.sh runs as. Adult maintainers only. Supplied through the gitignored
    owner.auto.tfvars, because these are people's names and the repository is public.
  EOT
  type        = list(string)
  default     = []
}

variable "evidence_search_accounts_user_names" {
  description = <<-EOT
    Identity Center user names assigned this environment's TubAccounts permission set, which the
    coach's `tub users` commands run as (v1-e39-t05). Adult maintainers only, never a student.
    Supplied through the gitignored owner.auto.tfvars.
  EOT
  type        = list(string)
  default     = []
}

variable "evidence_search_earlier_seasons" {
  description = <<-EOT
    Earlier seasons a student may pick on the search page (v1-e39-t18), by caselist slug, such as
    ["hspolicy25", "hsld25"]. Set in terraform.tfvars; name a season only once its index is
    published to reports/tub/search/seasons/<season>.json in this environment. Empty offers none.
  EOT
  type        = list(string)
  default     = []
}

# --- The tub's cut worker (v1-e42-t08-the-cut-worker-in-aws, ADR-0021) ---

variable "tub_cut_bucket_suffix" {
  description = "Suffix making the cut worker's result bucket name unique in S3's global namespace: the committed constant the other buckets use."
  type        = string
  default     = "a7508de8"
}

variable "tub_cut_image_digest" {
  description = <<-EOT
    The digest of the first cut worker image scripts/tub_cut_deploy.sh pushed, sha256:<64 hex digits>.
    Null, the default, applies everything but the function; set, it adds the function. Set once, in the
    gitignored owner.auto.tfvars: the deploy script moves the function to later images. A plan without
    it, once the function exists, destroys the function.
  EOT
  type        = string
  default     = null
}

# --- The weekly caselist run in the cloud (v1-e40-t02-secrets-token-store-and-login, ADR-0020) ---
#
# Identical in both roots; the people are in the gitignored owner.auto.tfvars. The image digest is
# what scripts/caselist_run_deploy.sh prints after a push (v1-e40-t03).

variable "caselist_credential_writer_user_names" {
  description = <<-EOT
    The Identity Center user assigned this environment's CaselistSecretWriter permission set: the
    coach, who writes the Tabroom password with `caselist auth set-password` and never reads it
    back. One person at most. Supplied through the gitignored owner.auto.tfvars.
  EOT
  type        = list(string)
  default     = []
}

variable "caselist_run_deployer_user_names" {
  description = <<-EOT
    The Identity Center users assigned this environment's CaselistRunDeployer permission set,
    which scripts/caselist_run_deploy.sh runs as: push the run's image, register its task
    definition, start a run by hand. Adult maintainers only. Supplied through the gitignored
    owner.auto.tfvars.
  EOT
  type        = list(string)
  default     = []
}

variable "caselist_image_digest" {
  description = <<-EOT
    The digest of the run image scripts/caselist_run_deploy.sh pushed, sha256:<64 hex digits>. Null,
    the default, applies the credentials, the network, the cluster, the repository and the deployer;
    set, it adds the login and run task definitions, pinned by this digest, and their Wednesday
    schedules (apply B).
  EOT
  type        = string
  default     = null
}

variable "caselist_login_schedule_enabled" {
  description = "Whether the Wednesday login schedule is enabled once it exists. False pauses the weekly login without destroying it."
  type        = bool
  default     = true
}

variable "caselist_run_schedule_enabled" {
  description = "Whether the Wednesday 06:00 run schedule is enabled once it exists. False, the default, until v1-e40-t04's bucket mode and the cutover (v1-e40-t06)."
  type        = bool
  default     = false
}

variable "caselist_run_late_alarm_actions_enabled" {
  description = "Whether the late-run alarm (no run recorded in seven days) emails the coach. False, the default, until the cutover's first recorded cloud run (v1-e40-t06): the alarm is in ALARM until a run records itself."
  type        = bool
  default     = false
}

# --- Calling the routed Bedrock models (v1-e05-t08-bedrock-invoke-access) ------------------------
#
# Identical in both roots; the people are in the gitignored owner.auto.tfvars.

variable "bedrock_invoker_user_names" {
  description = <<-EOT
    Identity Center user names assigned this environment's BedrockInvoker permission set, which a
    model call is made with through the profile models.aws_profile names. Adult maintainers only,
    never students. Supplied through the gitignored owner.auto.tfvars.
  EOT
  type        = list(string)
  default     = []
}
