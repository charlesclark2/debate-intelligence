# The two SecureString parameters the function reads once per cold start (ADR-0019 (d), keys and
# the secret), under /debate-<env>-tub/. Both use the AWS-managed aws/ssm key.
#
# They differ in where the value comes from, and so in whether it is in Terraform state:
#
#   client-secret  Terraform creates the app client, so the secret is in state already. It is
#                  copied here so the function reads it by name. Accepted: the state bucket is
#                  encrypted and restricted (PM, 2026-10-19).
#   cookie-keys    Never in state. Terraform writes a placeholder through `value_wo`, a write-only
#                  argument, and the operator writes the real keys with `aws ssm put-parameter
#                  --overwrite` (docs/runbooks/evidence-search.md). The app refuses the placeholder.
#
# Until v1-e39-t38 cookie-keys was made with `value` under `ignore_changes`, which does not keep a
# stored key out: the provider reads it back at every refresh and Terraform saves it in state. Two
# rules keep the keys the operator wrote, both measured with provider 5.100.0 (v1-e39-t38's report):
#
#   * `value_wo_version` stays 1. Raising it writes the placeholder over the keys.
#   * No other argument of cookie-keys changes. The provider rewrites the parameter for any change but
#     a tag's, and with the version unchanged it sends an empty value. That is why the description is
#     ignored: a new sentence here is not a change. A change that has to be made is made in one sitting
#     with new keys, by the runbook.

locals {
  parameter_path = "/${var.name_prefix}"

  # What the cookie-keys parameter holds until the runbook's step writes the real value. Not a
  # key: v1-e39-t05's app refuses to start a session while it reads this.
  cookie_keys_placeholder = jsonencode({
    placeholder = "Not a key. Write the real keys with the runbook's put-parameter step (docs/runbooks/evidence-search.md)."
  })
}

# tflint-ignore: aws_resource_missing_tags
resource "aws_ssm_parameter" "client_secret" {
  name        = "${local.parameter_path}/client-secret"
  description = "The ${var.environment} pilot's Cognito app client secret, copied from the client Terraform creates (ADR-0019 (d))."
  type        = "SecureString"
  value       = aws_cognito_user_pool_client.web.client_secret
}

# tflint-ignore: aws_resource_missing_tags
resource "aws_ssm_parameter" "cookie_keys" {
  name        = "${local.parameter_path}/cookie-keys"
  description = "The ${var.environment} pilot's session cookie keys: a JSON object with a current and a previous key, each 32 random bytes in base64. Written by the operator, never by Terraform (ADR-0019 (d))."
  type        = "SecureString"

  value_wo         = local.cookie_keys_placeholder
  value_wo_version = 1

  lifecycle {
    # Never `value`, `value_wo` or `value_wo_version`: see the top of this file.
    ignore_changes = [description]
  }
}
