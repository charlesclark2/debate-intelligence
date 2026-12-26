# The two provider keys (Q14): OpenAlex's and api.data.gov's, each a SecureString under
# /debate-<env>-tub-cut/. Terraform creates them with a placeholder, and the coach stores the real keys
# (docs/runbooks/cut-worker.md). The worker reads a placeholder as no key at all: OpenAlex then allows
# fewer searches and GovInfo is not asked. There is no contact email.
#
# **The placeholder is written with `value_wo`, a write-only argument.** With `value`, even under
# `ignore_changes`, the provider reads the stored key back at every refresh and Terraform saves it in
# state. Checked with provider 5.100.0 against a stand-in for Parameter Store (v1-e42-t08's report).
# `value_wo_version` is never raised: raising it would write the placeholder over the key.
#
# **No other argument changes either, but the tags.** The provider rewrites a parameter for any other
# change, and with the version unchanged it sends an empty value over the coach's key (measured in
# v1-e39-t38). So the description is ignored: a new sentence here is not a change.

locals {
  provider_keys = {
    "openalex-key"     = "OpenAlex's API key"
    "api-data-gov-key" = "The api.data.gov key GovInfo's search takes"
  }

  provider_key_names = { for key, _ in local.provider_keys : key => "${local.parameter_path}/${key}" }
}

# tflint-ignore: aws_resource_missing_tags
resource "aws_ssm_parameter" "provider_key" {
  for_each = local.provider_keys

  name        = local.provider_key_names[each.key]
  description = "${each.value}, for the ${var.environment} cut worker. Stored by the coach, never by Terraform (ADR-0021)."
  type        = "SecureString"

  value_wo         = "placeholder: not a key (docs/runbooks/cut-worker.md)"
  value_wo_version = 1

  lifecycle {
    # Never `value`, `value_wo` or `value_wo_version`: see the top of this file.
    ignore_changes = [description]
  }
}
