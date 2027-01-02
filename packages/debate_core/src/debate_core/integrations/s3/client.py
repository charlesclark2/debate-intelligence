"""Building the one S3 client the adapters in this package share, and the transfer settings.

Two things live here because both adapters need them and neither should own them: how a client is
built from a region and a profile, and how big a file has to be before it is uploaded in parts.
:func:`build_sts_client` is here for the first of those reasons: the takedown asks STS which role
its profile is signed in as (:mod:`debate_core.integrations.s3.caller_identity`), and that client
is built from a profile exactly as the S3 one is.

## Credentials

Nothing in this package reads a key or a token. :func:`build_s3_client` names a profile and a region
and leaves the rest to botocore's standard credential chain, so the same adapter runs against an
AWS SSO session on a laptop (`aws sso login --profile debate-dev-evidence`) and against an instance
or task role in the cloud, with no branch in our code and no long-lived access key anywhere
(`v1-e29-t01-aws-account-baseline`, ADR-0010).

A caller that passes no profile gets the chain's own answer, which is what `AWS_PROFILE` and a role
on an EC2 instance or an ECS task are for.

## Which bucket

:func:`build_s3_client` does not know and must not guess. The bucket name and the KMS key ARN come
from the environment root's Terraform outputs — `evidence_bucket_name` and `evidence_kms_key_arn`
in `infrastructure/envs/<env>/outputs.tf` — and reach an adapter through its constructor;
`v1-e29-t05-evidence-sync-cli` is what resolves them per `DEBATE_ENV` and passes them in. An
adapter with a bucket name compiled into it would be an adapter that writes dev evidence into prod
the first time someone copied a line.

## Where requests go

To AWS, unless the caller names an `endpoint_url`: the composition root passes the dev-only
`storage.s3.endpoint_url`, which is how the installed-build smoke checks reach moto on this machine
(`v1-e01-t21`). botocore has routes of its own for the same thing (`AWS_ENDPOINT_URL`,
`AWS_ENDPOINT_URL_S3`, `AWS_ENDPOINT_URL_STS`, and `endpoint_url` in the AWS config), which a client
honours unless built with `ignore_configured_endpoints`. A prod installation builds every client
with it, so that nothing in a prod environment can send the evidence store anywhere but AWS.

## Thread safety

Both adapters do their blocking S3 work in a worker thread (`asyncio.to_thread`) and share one
client across those threads, which is supported: a botocore client is safe to *call* from several
threads once it has been created. Creating one is not thread-safe, which is why it happens once, in
a constructor, and never inside a request.

## A client a request waits for

`for_a_request` bounds what one call may take (`v1-e39-t44`): five seconds to connect, ten for the next
byte, three tries, where boto3 would wait a minute and try five times. The pilot's function is stopped after
30 seconds, and a download that fails has to end its other connections before the request is answered.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from typing import TYPE_CHECKING, Any, Final

import boto3
from boto3.s3.transfer import TransferConfig
from botocore.config import Config

from debate_core.integrations.aws_session import AwsSession
from debate_core.integrations.s3.errors import S3Call, mapped_s3_errors

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

__all__ = [
    "DEFAULT_MULTIPART_PART_SIZE_BYTES",
    "DEFAULT_MULTIPART_THRESHOLD_BYTES",
    "MINIMUM_PART_SIZE_BYTES",
    "build_s3_client",
    "build_sts_client",
    "build_transfer_config",
]

DEFAULT_MULTIPART_THRESHOLD_BYTES = 64 * 1024 * 1024
"""Above this size, an upload or download is split into parts. 64 MiB.

Higher than boto3's own 8 MiB default, deliberately. Almost everything in the evidence store is a
disclosed file of a few hundred kilobytes, where a multipart upload is three requests instead of
one and a composite checksum instead of a plain one. The files that are genuinely big are camp
archives and season dumps, and those are far above 64 MiB. Configurable per adapter because a
future backfill running on a small instance may want smaller parts.
"""

DEFAULT_MULTIPART_PART_SIZE_BYTES = 16 * 1024 * 1024
"""Size of each part of a multipart transfer. 16 MiB.

S3 allows 10,000 parts, so this puts the largest uploadable object at 160 GiB — far beyond anything
the store will hold — while keeping a retried part small enough that losing one is cheap.
"""

MINIMUM_PART_SIZE_BYTES = 5 * 1024 * 1024
"""S3's own floor on every part but the last: 5 MiB.

Checked when an adapter is constructed rather than discovered when an upload fails halfway through a
120-gigabyte archive.
"""

_FOR_A_REQUEST: Final = Config(
    connect_timeout=5, read_timeout=10, retries={"total_max_attempts": 3, "mode": "standard"}
)


def build_s3_client(
    *,
    region: str | None = None,
    profile: str | None = None,
    profile_setting: str | None = None,
    endpoint_url: str | None = None,
    ignore_configured_endpoints: bool = False,
    session: AwsSession | None = None,
    for_a_request: bool = False,
) -> S3Client:
    """Return an S3 client for `region`, using `profile` from the shared AWS config when given.

    `profile_setting` is the name of the setting `profile` came from (`"storage.s3.aws_profile"`,
    `"DEBATE_REMOVAL_PROFILE"`), which is what the error for a profile the config lacks names.
    `endpoint_url` and `ignore_configured_endpoints` decide where its requests go (module docstring,
    "Where requests go"). `session` is one the caller shares between its clients, all of one identity, in
    place of `region` and `profile`; `for_a_request` bounds each call (module docstring).

    Without one, a new :class:`boto3.session.Session` per call rather than the module-level default
    session, so that two adapters built for two profiles — an everyday one and the takedown one from
    `docs/runbooks/caselist-removal.md` — cannot end up sharing credentials because one of them was
    constructed second.

    *Credentials* are resolved lazily by botocore, so an expired session surfaces at the adapter's
    first call rather than here. The *profile* is not: naming one that is not in the shared AWS
    config raises `ProfileNotFound` from this constructor, which is why the construction is wrapped
    too. The caller gets :class:`~debate_core.application.errors.StoreProfileNotConfigured`, a
    configuration error naming `profile_setting` and never a login (`v1-e29-t07`), and no botocore
    exception leaves this package — the promise :mod:`debate_core.integrations.s3.errors` exists to
    keep, which a constructor outside the translation would have quietly excepted itself from.
    """
    config = _endpoint_config(ignore_configured_endpoints)
    if for_a_request:
        config = config.merge(_FOR_A_REQUEST)
    if session is not None:
        return session.client("s3", endpoint_url=endpoint_url, config=config)
    with _session_errors(profile, profile_setting):
        own = boto3.session.Session(profile_name=profile, region_name=region)
        # `Session.client` is overloaded once per AWS service, and boto3-stubs only types the services
        # whose stub package is installed — `s3` here. The overloads for every other service therefore
        # return Unknown, which strict mode reports on the symbol as a whole even though the call this
        # module makes resolves to `S3Client`. Narrowed to this one line rather than turned off.
        return own.client(  # pyright: ignore[reportUnknownMemberType]
            "s3", endpoint_url=endpoint_url, config=config
        )


def build_sts_client(
    *,
    region: str | None = None,
    profile: str | None = None,
    profile_setting: str | None = None,
    endpoint_url: str | None = None,
    ignore_configured_endpoints: bool = False,
) -> Any:
    """Return an STS client for `region`, using `profile` exactly as :func:`build_s3_client` does.

    For :class:`~debate_core.integrations.s3.caller_identity.StsCallerIdentity`, which asks which
    role `profile` is signed in as. A session of its own, like every client here, built from the
    same profile name as the S3 client it is asked about: the two read one entry of one AWS config,
    so they are one role. A profile the config lacks is the same
    :class:`~debate_core.application.errors.StoreProfileNotConfigured`, naming `profile_setting`.
    It goes where the S3 client goes: the same `endpoint_url`, the same rule for botocore's own.

    Typed `Any` because boto3-stubs is installed for `s3` only; the adapter narrows it to the one
    operation it calls.
    """
    with _session_errors(profile, profile_setting):
        session = boto3.session.Session(profile_name=profile, region_name=region)
        return session.client(  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            "sts", endpoint_url=endpoint_url, config=_endpoint_config(ignore_configured_endpoints)
        )


def _endpoint_config(ignore_configured_endpoints: bool) -> Config:
    """botocore's switch for its own endpoint routes: the variables and the config's `endpoint_url`."""
    # botocore has taken this argument since 1.31; the botocore-stubs installed here do not list it,
    # and test_s3_client_endpoints.py is what shows it works. Narrowed to this one line.
    return Config(ignore_configured_endpoint_urls=ignore_configured_endpoints)  # pyright: ignore[reportCallIssue]


def _session_errors(profile: str | None, profile_setting: str | None) -> AbstractContextManager[None]:
    """Translate what building a session for `profile` raises: no botocore exception leaves here."""
    return mapped_s3_errors(
        S3Call(
            operation="CreateSession",
            bucket="",
            entity="AWS session",
            key="",
            profile=profile,
            profile_setting=profile_setting,
        )
    )


def build_transfer_config(
    *,
    multipart_threshold_bytes: int = DEFAULT_MULTIPART_THRESHOLD_BYTES,
    multipart_part_size_bytes: int = DEFAULT_MULTIPART_PART_SIZE_BYTES,
) -> TransferConfig:
    """Return the boto3 transfer settings for one adapter, after checking they are usable.

    Raises :class:`ValueError` when a part size is below S3's own 5 MiB minimum
    (:data:`MINIMUM_PART_SIZE_BYTES`) or when either size is not positive. A threshold *below* the
    part size is allowed and means "use a multipart transfer for anything over the threshold, in one
    part if that is all it takes", which is exactly how the multipart tests keep a fixture small.
    """
    if multipart_threshold_bytes <= 0:
        raise ValueError(f"multipart threshold must be positive: {multipart_threshold_bytes}")
    if multipart_part_size_bytes < MINIMUM_PART_SIZE_BYTES:
        raise ValueError(
            f"multipart part size must be at least S3's minimum of {MINIMUM_PART_SIZE_BYTES} bytes: "
            f"{multipart_part_size_bytes}"
        )
    return TransferConfig(
        multipart_threshold=multipart_threshold_bytes,
        multipart_chunksize=multipart_part_size_bytes,
    )
