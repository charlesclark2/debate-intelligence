#!/usr/bin/env bash
#
# Build the tub's cut worker's image, push it, point the environment's worker at it, and prove that it
# starts.
#
#     scripts/tub_cut_deploy.sh dev
#     scripts/tub_cut_deploy.sh prod
#     scripts/tub_cut_deploy.sh dev --dry-run
#     scripts/tub_cut_deploy.sh dev --read-back
#     scripts/tub_cut_deploy.sh dev --check-anthropic-key
#
# Spec: plan_specs/v1/e42-student-web-card-cutting/t08-the-cut-worker-in-aws.yaml. Decision: ADR-0021.
# Operator steps, including the first deploy into an environment: docs/runbooks/cut-worker.md.
#
# **An operator runs this, never CI and never an agent session.** It runs as the TubDeployer permission
# set, through the SSO profile debate-<env>-tub-deployer, and follows scripts/tub_deploy.sh.
#
# **It deploys the cut worker, debate-<env>-tub-cut, and never the tub's own function,
# debate-<env>-tub.** That one is scripts/tub_deploy.sh's, and waits for the PM while the search index's
# format 5 is not cleared. The script refuses before it does anything if its own name for the function is
# not the worker's.
#
# What it does, in order:
#
#   1. checks the tools it needs, and that the Docker daemon answers;
#   2. for prod, refuses unless the checkout is clean, on main, and equal to origin/main (ADR-0013);
#   3. derives the base image's Python from packages/debate_core/pyproject.toml's requires-python;
#   4. stages the build context: requirements.txt exported from uv.lock with hashes, wheels of
#      debate-core and debate-workers, and the committed config/ and prompts/;
#   5. builds the linux/arm64 image with provenance attestations off;
#   6. pushes it to debate-<env>-tub-cut and reads back the digest it was pushed as;
#   7. points the worker at repository@sha256:<digest>, never at a tag, waits for function-updated, and
#      reads the digest the function runs back;
#   8. the read-back: invokes the worker with a job id that does not exist. It answers `not-claimed`,
#      which shows that the image starts, that its settings and routes are ones a web cut may run with,
#      and that its role reaches the job table. No key is read, nothing is searched and no model is
#      called, so it spends nothing.
#
# If the function does not exist yet, which is the case on an environment's first deploy, the script
# stops after step 6 and prints the line that makes Terraform create it.
#
# --dry-run runs steps 1 to 5 and makes no AWS call. --read-back runs step 8 alone, with no Docker.
#
# --check-anthropic-key asks the deployed worker whether Anthropic accepts the key stored for it
# (v1-e42-t14). The worker asks for one list of models, which is not billed, and answers with one of four
# words. It works while cutting is off, touches no job, and never shows the key.
#
# A push or an update is refused on a Wednesday, the weekly caselist run's day.
#
# Written for bash 3.2, which is what macOS ships.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOCKERFILE="${REPO_ROOT}/packages/debate_workers/Dockerfile"
PYTHON_DECLARATION="${REPO_ROOT}/packages/debate_core/pyproject.toml"

# ADR-0010: everything is in us-east-1.
readonly AWS_REGION_FOR_WORKER="us-east-1"
readonly IMAGE_PLATFORM="linux/arm64"
readonly BASE_IMAGE_REPOSITORY="public.ecr.aws/lambda/python"

# A well-formed job id that no job has: a real one is a hash of an account and a submission.
readonly NO_SUCH_JOB="00000000000000000000000000000000"

usage() {
  cat <<'USAGE'
Usage: scripts/tub_cut_deploy.sh <dev|prod> [--dry-run | --read-back | --check-anthropic-key]

  dev          deploy dev's cut worker (debate-dev-tub-cut)
  prod         deploy prod's cut worker (debate-prod-tub-cut); refused unless the checkout is
               clean, on main, and equal to origin/main
  --dry-run    build the image and stop: no push, no update, no AWS call
  --read-back  only invoke the deployed worker with a job id that does not exist
  --check-anthropic-key
               only ask the deployed worker whether Anthropic accepts its stored key

This script never deploys the tub itself, which is scripts/tub_deploy.sh's.
USAGE
}

fail() {
  echo "cut worker deploy: $*" >&2
  exit 1
}

step() {
  echo
  echo "==> $*"
}

# --- Arguments --------------------------------------------------------------------------------

environment=""
mode="deploy"

while [ $# -gt 0 ]; do
  case "$1" in
    dev | prod)
      [ -z "${environment}" ] || fail "give exactly one environment, not '${environment}' and '$1'."
      environment="$1"
      ;;
    --dry-run | --read-back | --check-anthropic-key)
      [ "${mode}" = "deploy" ] || fail "give one of --dry-run, --read-back and --check-anthropic-key, not both."
      mode="${1#--}"
      ;;
    -h | --help)
      usage
      exit 0
      ;;
    debate-dev-tub | debate-prod-tub)
      fail "refused: '$1' is the tub's own function. This script deploys the cut worker and nothing else."
      ;;
    *)
      usage >&2
      fail "unrecognised argument '$1'."
      ;;
  esac
  shift
done

[ -n "${environment}" ] || {
  usage >&2
  fail "say which environment to deploy: dev or prod."
}

deploy_profile="debate-${environment}-tub-deployer"
resource_name="debate-${environment}-tub-cut"

# The one name every command below uses, for the repository and the function alike. TubDeployer may
# update the tub's own function too, so a slip in the line above would redeploy the tub.
case "${resource_name}" in
  debate-dev-tub-cut | debate-prod-tub-cut) ;;
  *) fail "refused: '${resource_name}' is not a cut worker. Nothing has been built, pushed or updated." ;;
esac

if [ "${mode}" = "deploy" ] && [ "$(TZ=America/Chicago date +%u)" = 3 ]; then
  fail "refused: it is Wednesday in Chicago, the weekly caselist run's day. Deploy tomorrow. Nothing has been built or pushed."
fi

# --- The tools this needs ---------------------------------------------------------------------

if [ "${mode}" = "deploy" ] || [ "${mode}" = "dry-run" ]; then
  if ! command -v docker > /dev/null 2>&1; then
    fail "Docker is not installed or not on PATH, and this script builds the worker's image with it. Install Docker Desktop, then run this again. Nothing has been built or pushed."
  fi
  if ! docker info > /dev/null 2>&1; then
    fail "Docker is installed but its daemon is not answering. Start Docker Desktop, wait until it says it is running, then run this again. Nothing has been built or pushed."
  fi
  if ! docker buildx version > /dev/null 2>&1; then
    fail "docker buildx is not available. It ships with Docker Desktop; update Docker Desktop, then run this again."
  fi
  for tool in git uv; do
    command -v "${tool}" > /dev/null 2>&1 || fail "${tool} is not on PATH."
  done
fi

if [ "${mode}" != "dry-run" ]; then
  command -v aws > /dev/null 2>&1 || fail "aws is not on PATH."
fi

aws_worker() {
  AWS_PROFILE="${deploy_profile}" aws --region "${AWS_REGION_FOR_WORKER}" "$@"
}

work_dir="$(mktemp -d "${TMPDIR:-/tmp}/tub-cut-image.XXXXXX")"
trap 'rm -rf "${work_dir}"' EXIT

# --- The read-back, and the check of the key --------------------------------------------------

# Invokes the worker with $1, and leaves its answer in ${answer}.
answer=""
ask_worker() {
  local answer_file="${work_dir}/answer.json" function_error
  : > "${answer_file}"
  function_error="$(
    aws_worker lambda invoke --function-name "${resource_name}" \
      --invocation-type RequestResponse --cli-binary-format raw-in-base64-out --cli-read-timeout 180 \
      --payload "$1" \
      --query FunctionError --output text "${answer_file}"
  )" || fail "could not invoke ${resource_name} with profile ${deploy_profile}."
  answer="$(cat "${answer_file}")"
  if [ "${function_error}" != "None" ]; then
    fail "the worker failed to start or to reach its table: ${answer}. Read its log group ${resource_name}."
  fi
}

read_back() {
  step "Invoking ${resource_name} with a job id that does not exist"
  ask_worker "{\"job_id\": \"${NO_SUCH_JOB}\"}"
  if [ "$(printf '%s' "${answer}" | tr -d '[:space:]')" != '{"outcome":"not-claimed"}' ]; then
    fail "the worker answered '${answer}', not {\"outcome\": \"not-claimed\"}."
  fi
  echo "${answer}"
}

check_anthropic_key() {
  step "Asking ${resource_name} whether Anthropic accepts its key"
  ask_worker '{"check": "anthropic-key"}'
  case "$(printf '%s' "${answer}" | tr -d '[:space:]')" in
    '{"anthropic":"accepted"}') echo "Anthropic accepts the key ${resource_name} reads." ;;
    '{"anthropic":"refused"}') fail "Anthropic refused the key ${resource_name} reads. Make a new one and store it (docs/runbooks/cut-worker.md)." ;;
    '{"anthropic":"no-key"}') fail "${resource_name} holds no key for Anthropic: it is missing, or is still the placeholder." ;;
    '{"anthropic":"not-reached"}') fail "Anthropic did not say, so nothing is known of the key. Try again in a few minutes." ;;
    *) fail "${resource_name} cannot check the key: the build it runs is older than v1-e42-t14. Deploy it first." ;;
  esac
}

if [ "${mode}" = "check-anthropic-key" ]; then
  check_anthropic_key
  exit 0
fi

if [ "${mode}" = "read-back" ]; then
  read_back
  echo
  echo "Read back: ${resource_name} starts, and claimed nothing."
  exit 0
fi

# --- The prod guard (ADR-0013) ----------------------------------------------------------------
#
# It runs in --dry-run too: a rehearsal that skipped it would rehearse the wrong thing.

assert_prod_source_is_main() {
  local branch head origin_main

  if [ -n "$(git -C "${REPO_ROOT}" status --porcelain)" ]; then
    fail "prod refused: the checkout has uncommitted changes. Prod is built from a clean main."
  fi

  branch="$(git -C "${REPO_ROOT}" rev-parse --abbrev-ref HEAD)"
  if [ "${branch}" != "main" ]; then
    fail "prod refused: on branch '${branch}', not main. Promote dev to main first (ADR-0013)."
  fi

  git -C "${REPO_ROOT}" fetch --quiet origin main \
    || fail "prod refused: could not fetch origin/main to compare against."

  head="$(git -C "${REPO_ROOT}" rev-parse HEAD)"
  origin_main="$(git -C "${REPO_ROOT}" rev-parse origin/main)"
  if [ "${head}" != "${origin_main}" ]; then
    fail "prod refused: HEAD (${head}) is not origin/main (${origin_main}). Pull or push first."
  fi
}

if [ "${environment}" = "prod" ]; then
  step "Checking this checkout may deploy prod"
  assert_prod_source_is_main
  echo "clean, on main, and equal to origin/main."
fi

commit_sha="$(git -C "${REPO_ROOT}" rev-parse HEAD)"
image_tag="${commit_sha}"
if [ -n "$(git -C "${REPO_ROOT}" status --porcelain)" ]; then
  # dev may be deployed from work in progress; the tag says so.
  image_tag="${commit_sha}-uncommitted-$(date -u +%Y%m%dT%H%M%SZ)"
fi

# --- The base image's Python ------------------------------------------------------------------
#
# The declaration has to name exactly one minor, as `>=X.Y,<X.Y+1`; anything wider would leave the base
# image's tag a guess.

step "Reading the Python the image is built on from ${PYTHON_DECLARATION#"${REPO_ROOT}/"}"

declared="$(sed -n 's/^requires-python[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "${PYTHON_DECLARATION}" | head -n 1)"
python_bounds='^>=([0-9]+)\.([0-9]+),<([0-9]+)\.([0-9]+)$'
if [[ ! "$(printf '%s' "${declared}" | tr -d ' ')" =~ ${python_bounds} ]]; then
  fail "requires-python is '${declared}', not the '>=X.Y,<X.Z' form this script reads."
fi
if [ "${BASH_REMATCH[1]}" != "${BASH_REMATCH[3]}" ] || [ $((BASH_REMATCH[2] + 1)) -ne "${BASH_REMATCH[4]}" ]; then
  fail "requires-python is '${declared}', which allows more than one Python minor. The worker's base image has to be exactly one."
fi
python_version="${BASH_REMATCH[1]}.${BASH_REMATCH[2]}"
echo "requires-python ${declared}: ${BASE_IMAGE_REPOSITORY}:${python_version}"

# --- Stage the build context ------------------------------------------------------------------

staging_dir="${work_dir}/context"
mkdir -p "${staging_dir}/wheels" "${staging_dir}/files"

step "Staging the build context in ${staging_dir}"

uv export --directory "${REPO_ROOT}" --package debate-workers --frozen --no-dev --no-emit-workspace \
  --format requirements.txt --output-file "${staging_dir}/requirements.txt" > /dev/null \
  || fail "uv export failed: is uv.lock in step with pyproject.toml? (uv lock --check)"

for package in debate-core debate-workers; do
  uv build --directory "${REPO_ROOT}" --package "${package}" --wheel --out-dir "${staging_dir}/wheels" > /dev/null \
    || fail "uv build --package ${package} failed."
done

# Only what git tracks: a stray file in config/, such as somebody's .env, never reaches the image.
git -C "${REPO_ROOT}" ls-files -z -- config prompts > "${work_dir}/files.list" \
  || fail "could not list config/ and prompts/."
while IFS= read -r -d '' path; do
  mkdir -p "${staging_dir}/files/$(dirname "${path}")"
  cp "${REPO_ROOT}/${path}" "${staging_dir}/files/${path}" || fail "could not stage ${path}."
done < "${work_dir}/files.list"
for needed in config/cut_worker.toml prompts/prompts.lock.json; do
  [ -f "${staging_dir}/files/${needed}" ] || fail "${needed} is not among the files git tracks, and the worker cannot run without it."
done

# --- Build ------------------------------------------------------------------------------------

local_image="${resource_name}:${image_tag}"

step "Building ${local_image} for ${IMAGE_PLATFORM}"

docker buildx build \
  --platform "${IMAGE_PLATFORM}" \
  --provenance=false \
  --build-arg "PYTHON_VERSION=${python_version}" \
  --file "${DOCKERFILE}" \
  --tag "${local_image}" \
  --load \
  "${staging_dir}" \
  || fail "the image did not build. Nothing has been pushed."

if [ "${mode}" = "dry-run" ]; then
  echo
  echo "Dry run complete. ${local_image} built; nothing was pushed and no AWS call was made."
  exit 0
fi

# --- Push -------------------------------------------------------------------------------------

step "Pushing to ${resource_name} (profile ${deploy_profile})"

account_id="$(aws_worker sts get-caller-identity --query Account --output text)" \
  || fail "could not identify the account with profile ${deploy_profile}. Are you signed in (aws sso login --sso-session debate)?"
registry="${account_id}.dkr.ecr.${AWS_REGION_FOR_WORKER}.amazonaws.com"
repository="${registry}/${resource_name}"

aws_worker ecr get-login-password | docker login --username AWS --password-stdin "${registry}" > /dev/null \
  || fail "could not sign Docker in to ${registry} with profile ${deploy_profile}."

docker tag "${local_image}" "${repository}:${image_tag}"
docker push "${repository}:${image_tag}" > /dev/null \
  || fail "the push to ${repository} failed. Does the repository exist (the runbook's first apply)?"

image_digest="$(
  docker image inspect --format '{{range .RepoDigests}}{{println .}}{{end}}' "${repository}:${image_tag}" \
    | sed -n "s|^${repository}@\(sha256:[0-9a-f]\{64\}\)$|\1|p" | head -n 1
)"
[ -n "${image_digest}" ] || fail "pushed, but could not read the digest the registry gave the image."
image_uri="${repository}@${image_digest}"
echo "pushed: ${image_uri}"

# --- Update the worker ------------------------------------------------------------------------

step "Pointing ${resource_name} at ${image_digest}"

lookup_error_file="${work_dir}/get-function-configuration.err"
if ! aws_worker lambda get-function-configuration --function-name "${resource_name}" \
  --query FunctionName --output text > /dev/null 2> "${lookup_error_file}"; then
  if grep -q "ResourceNotFoundException" "${lookup_error_file}"; then
    echo
    echo "The image is in ${resource_name}'s repository, and the function does not exist yet."
    echo "Add this line to infrastructure/envs/${environment}/owner.auto.tfvars, then plan and apply"
    echo "(docs/runbooks/cut-worker.md), which creates the function from this image:"
    echo
    echo "    tub_cut_image_digest = \"${image_digest}\""
    exit 0
  fi
  cat "${lookup_error_file}" >&2
  fail "could not read the function ${resource_name} with profile ${deploy_profile}."
fi

aws_worker lambda update-function-code \
  --function-name "${resource_name}" \
  --image-uri "${image_uri}" \
  --query LastUpdateStatus --output text > /dev/null \
  || fail "update-function-code was refused. The image is pushed; the worker still runs the previous one."

aws_worker lambda wait function-updated --function-name "${resource_name}" \
  || fail "the worker did not reach a successful update. Read its LastUpdateStatusReason in the console before deploying again."

running_image="$(aws_worker lambda get-function --function-name "${resource_name}" --query Code.ResolvedImageUri --output text)" \
  || fail "could not read back the image ${resource_name} runs."
[ "${running_image##*@}" = "${image_digest}" ] \
  || fail "the worker runs '${running_image}', not ${image_digest}."

read_back

echo
echo "Deployed ${commit_sha} to ${environment}'s cut worker."
echo "Function ${resource_name} runs ${image_uri}"
