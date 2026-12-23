# syntax=docker/dockerfile:1
# check=skip=InvalidDefaultArgInFrom
#
# The tub's cut worker's container image (ADR-0021 (1) 1, v1-e42-t08). Built by
# scripts/tub_cut_deploy.sh, never by hand and never by CI:
#
#   docker buildx build --platform linux/arm64 --provenance=false \
#     --build-arg PYTHON_VERSION=<the one Python requires-python allows> \
#     -f packages/debate_workers/Dockerfile <staging directory>
#
# The build context is a staging directory the script fills, not the repository: requirements.txt
# (exported from uv.lock with hashes), wheels/ (debate-core and debate-workers, built by uv) and files/
# (the committed config/ and prompts/). So nothing else in the checkout can end up in the image.
#
# It sets no environment variable. What a cut may do is files/config/cut_worker.toml's, and the names of
# the worker's resources are the function's own (infrastructure/modules/tub_cut).

# The base image follows packages/debate_core/pyproject.toml's requires-python, which the script reads.
ARG PYTHON_VERSION

FROM public.ecr.aws/lambda/python:${PYTHON_VERSION}

COPY requirements.txt /tmp/build/requirements.txt
COPY wheels/ /tmp/build/wheels/

# Third-party packages exactly as uv.lock pins them, each checked against its hash and taken only as a
# published wheel; then the two workspace packages, with no dependency resolution of their own.
RUN pip install --no-cache-dir --disable-pip-version-check --require-hashes --only-binary=:all: \
      -r /tmp/build/requirements.txt \
 && pip install --no-cache-dir --disable-pip-version-check --no-deps /tmp/build/wheels/*.whl \
 && rm -rf /tmp/build

# TUB_CUT_FILES_ROOT, as the module sets it. Lambda runs the function as a user of its own, so the files
# are readable by every user whatever the umask they were staged under.
COPY files/ /opt/cut-worker/
RUN chmod -R a+rX /opt/cut-worker

# The base image's own entrypoint runs this handler.
CMD ["debate_workers.cut_handler.handler"]
