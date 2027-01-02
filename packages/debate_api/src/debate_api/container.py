"""The pilot app's composition root: the only module in debate_api that builds an adapter.

It reads :class:`~debate_api.configuration.PilotConfiguration` from the environment, reads the
client secret and the cookie keys from Parameter Store once (a cold start), refuses the
placeholder keys, and wires the Cognito, audit and parameter adapters from
`debate_core.integrations` into the two use cases. It also builds the search index holder over the
evidence bucket (`v1-e39-t06`), which fetches nothing until the first search: a cold start reads
only the two parameters. The holder re-reads the suppression list through the same bucket adapter,
and the access audit writes to the same audit stream as the account page (`v1-e39-t07`). The card
download (`v1-e39-t08`) builds files with the E33 writer and its parser, reading each source from the
evidence bucket through an `S3SnapshotStore` per `raw/` prefix (`raw/caselist/<slug>`, or a camp
file's `raw/openev/<year>`), on the same client; it writes nothing anywhere. The landscape pages
(`v1-e39-t17`) read `reports/landscape/` through an `S3EvidenceObjectStore` on the same client, held
by a :class:`~debate_core.application.tub.landscape_pages.LandscapeShelf` that renders each newest
bundle once with :func:`~debate_api.landscape_markdown.render_bundle`. A second store, on threads of its
own, reads the earlier topics' reports (`v1-e39-t39`), whose names come from the image's
`config/argument_taxonomy.yaml` the first time `/landscape` is opened. The backfile seasons the
configuration offers (`v1-e39-t18`) each get a holder of their own, built when a student first picks
that season, reading the season's pointer under the same grant, into a directory of its own under
`/tmp`, and re-reading the same suppression list; :class:`~debate_core.application.season_indexes.
SeasonIndexes` keeps one at a time. Web cutting
(`v1-e42-t03`) is built only on a function that was given its table, bucket and worker; the prompts and
routing its form follows are read from the image the first time a cut page asks (`v1-e42-t04`). Routes
ask `app.state.pilot` for the use cases and never import an adapter (the import contracts and
`scripts/check_thin_handlers.py` hold them to that).

uvicorn's app factory is here too, :func:`create_app_from_environment` (`v1-e39-t23`), so that
:mod:`debate_api.app` never imports this module: a test that builds the app with its own services
then reaches none of the adapters above.

A student waits while all this is built, so it is built once and no sooner than it is needed
(`v1-e39-t44`): every AWS client comes from one session
(:class:`~debate_core.integrations.aws_session.AwsSession`), and the clients that neither sign-in nor
search needs, web cutting's four and those of the feature requests and the reviews, are made by the first
call that needs them. Everything that reads or checks a setting still runs here, at the start.

The function's role allows exactly what is built here and nothing more (ADR-0019, The function's
role): `ssm:GetParameter` on the two parameters, `logs:CreateLogStream` and `logs:PutLogEvents` on
its audit group, `s3:GetObject` under `reports/tub/search/` for the index, which the holder
reads to a directory of its own in the function's ephemeral storage, `/tmp/tub-index`, and
`s3:GetObject` on `manifests/_suppression/suppression-list.jsonl` and on current objects under `raw/`,
for a download's sources, and `s3:ListBucket` limited to the prefix `reports/landscape/` with
`s3:GetObject` under it, for the landscape pages, and `dynamodb:UpdateItem` and `dynamodb:Query` on the three
kinds of item that hold the counts of how the site is used, and what the three that hold debaters' feature
requests need (`v1-e42-t31`) and the three that hold their reviews of the site (`v1-e42-t32`). The Cognito
calls need no IAM grant: the token-authorized ones send the student's access token through an
unsigned client, and the OAuth endpoints take the client secret.
"""

from __future__ import annotations

import os
import tempfile
import uuid
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from functools import cache, partial
from pathlib import Path

from fastapi import FastAPI

from debate_api.app import create_app
from debate_api.app_logging import configure_app_logging
from debate_api.configuration import PilotConfiguration, parse_cookie_keys
from debate_api.cutting import Cutting, may_cut
from debate_api.landscape_markdown import render_bundle
from debate_api.state import PilotServices, RequestServices, ReviewServices, UsageServices
from debate_core.application.card_download import CardDownloadService
from debate_core.application.caselist.camp_metadata import load_camp_aliases
from debate_core.application.cut_jobs.service import CutJobService
from debate_core.application.cut_jobs.spending import WEB_CUT_CAPS
from debate_core.application.cut_jobs.stops import CutStops
from debate_core.application.cut_jobs.student_cuts import StudentCuts
from debate_core.application.cut_jobs.team_spending import TeamSpending
from debate_core.application.evidence_search import EvidenceSearchService
from debate_core.application.ports.persistence import SnapshotStore
from debate_core.application.ports.tub import AuditSink
from debate_core.application.search_index_holder import SearchIndexHolder
from debate_core.application.season_indexes import SeasonIndexes, season_pointer_key
from debate_core.application.tub.access_audit import AccessAuditService
from debate_core.application.tub.account_page import AccountPageService
from debate_core.application.tub.landscape_pages import TOPIC_ROWS_AT_ONCE, LandscapeShelf
from debate_core.application.tub.landscape_topic_names import landscape_topic_names
from debate_core.application.tub.request_pages import CoachsRequests, RequestSending
from debate_core.application.tub.review_asking import ReviewAsking
from debate_core.application.tub.review_pages import CoachsReviews, ReviewAnswering
from debate_core.application.tub.sign_in import SignInService
from debate_core.application.tub.usage_counting import UsageCounting
from debate_core.application.tub.usage_page import SiteUsage
from debate_core.integrations.aws_session import AwsSession, on_first_use
from debate_core.integrations.cloudwatch_audit import CloudWatchAuditSink, build_logs_client
from debate_core.integrations.cognito import (
    CognitoIdTokenVerifier,
    CognitoOAuthClient,
    CognitoSelfService,
    PublishedKeySet,
    UrllibTransport,
    build_cognito_self_service_client,
    issuer_for,
)
from debate_core.integrations.cut_jobs import (
    DynamoDbCutJobStore,
    DynamoDbTeamMonths,
    LambdaCutWorkerStarter,
    S3CutResultStore,
    build_dynamodb_client,
    build_lambda_client,
    build_result_bucket_client,
    build_team_months_client,
)
from debate_core.integrations.cut_jobs.choice_files import ARGUMENT_TAXONOMY_FILE, CutChoiceFiles
from debate_core.integrations.cut_jobs.feature_requests import DynamoDbFeatureRequests
from debate_core.integrations.cut_jobs.reviews import DynamoDbReviewAsker, DynamoDbReviews
from debate_core.integrations.cut_jobs.tub_activity import DynamoDbUsageCounts, build_activity_client
from debate_core.integrations.docx_file_writer.base_template import load_base_template
from debate_core.integrations.docx_file_writer.writer import DocxEvidenceFileWriter
from debate_core.integrations.docx_parser.package import declared_document_bytes
from debate_core.integrations.docx_parser.parser import DebateDocxParser
from debate_core.integrations.local.search_index_object import object_decoder
from debate_core.integrations.local.search_index_reader import SqliteSearchIndexReader
from debate_core.integrations.parameter_store import build_ssm_client, read_secure_parameter
from debate_core.integrations.s3 import (
    S3EvidenceObjectStore,
    S3SearchIndexSource,
    S3SnapshotStore,
    build_s3_client,
)
from debate_core.integrations.s3.earlier_reports import S3EarlierReports

__all__ = [
    "INDEX_DIRECTORY_NAME",
    "SEASON_DIRECTORY_NAME",
    "build_pilot_services",
    "create_app_from_environment",
]

INDEX_DIRECTORY_NAME = "tub-index"
"""The holder's own directory under the function's `/tmp`, which nothing else writes to."""

SEASON_DIRECTORY_NAME = "tub-index-seasons"
"""The season holders' directory under `/tmp`: one season's file at a time, never the current index's."""


def _now() -> datetime:
    return datetime.now(UTC)


def create_app_from_environment() -> FastAPI:
    """The function's app, as uvicorn's `--factory` builds it: its services from this process's environment.

    Building them reads the client secret and the cookie keys from Parameter Store, and refuses to
    go on if the cookie keys are still Terraform's placeholder
    (:class:`~debate_api.configuration.CookieKeysNotSet`), so a misconfigured function never starts.
    It first sends the function's log lines to stderr, its app log (:mod:`debate_api.app_logging`).
    """
    configure_app_logging()
    return create_app(build_pilot_services(os.environ))


def build_pilot_services(environ: Mapping[str, str]) -> PilotServices:
    """The app's services for this function, from its environment and its two parameters."""
    configuration = PilotConfiguration.from_environment(environ)
    session = AwsSession(region=configuration.region)
    parameters = build_ssm_client(region=configuration.region, session=session)
    cookie_keys = parse_cookie_keys(read_secure_parameter(parameters, configuration.cookie_keys_parameter))
    client_secret = read_secure_parameter(parameters, configuration.client_secret_parameter)

    transport = UrllibTransport()
    issuer = issuer_for(configuration.region, configuration.user_pool_id)
    identity_provider = CognitoOAuthClient(
        login_origin=configuration.login_origin,
        public_origin=configuration.public_origin,
        client_id=configuration.client_id,
        client_secret=client_secret,
        id_tokens=CognitoIdTokenVerifier(
            issuer=issuer,
            client_id=configuration.client_id,
            key_set=PublishedKeySet(issuer=issuer, transport=transport),
            clock=_now,
        ),
        transport=transport,
    )
    self_service = CognitoSelfService(
        client=build_cognito_self_service_client(region=configuration.region, session=session)
    )
    # One stream per execution environment, made the first time it writes: the role may create
    # streams in its own audit group, and streams never collide between environments.
    audit = CloudWatchAuditSink(
        client=build_logs_client(profile=None, region=configuration.region, session=session),
        log_group=configuration.audit_log_group,
        log_stream=f"tub-app-{_now():%Y-%m-%d}-{uuid.uuid4().hex}",
        create_stream=True,
    )
    s3 = build_s3_client(region=configuration.region, session=session, for_a_request=True)
    evidence = S3SearchIndexSource(bucket=configuration.evidence_bucket, client=s3)
    build_service = partial(
        EvidenceSearchService,
        count_cap=configuration.result_count_cap,
        passage_share_percent=configuration.passage_share_percent,
    )
    search_index = SearchIndexHolder(
        evidence,
        directory=Path(tempfile.gettempdir()) / INDEX_DIRECTORY_NAME,
        open_reader=_open_index,
        object_decoder=object_decoder,
        clock=_now,
        build_service=build_service,
        suppression_list=evidence,
    )

    def season_holder(season: str) -> SearchIndexHolder:
        return SearchIndexHolder(
            S3SearchIndexSource(
                bucket=configuration.evidence_bucket, client=s3, pointer_key=season_pointer_key(season)
            ),
            directory=Path(tempfile.gettempdir()) / SEASON_DIRECTORY_NAME,
            open_reader=_open_index,
            object_decoder=object_decoder,
            clock=_now,
            build_service=build_service,
            suppression_list=evidence,
        )

    seasons = SeasonIndexes(configuration.earlier_seasons, season_holder)
    access_audit = AccessAuditService(audit=audit, clock=_now)
    parser = DebateDocxParser()
    base = load_base_template()
    source_stores: dict[str, SnapshotStore] = {}

    def source_store(prefix: str) -> SnapshotStore:
        if prefix not in source_stores:
            source_stores[prefix] = S3SnapshotStore(
                bucket=configuration.evidence_bucket, prefix=prefix, client=s3
            )
        return source_stores[prefix]

    counts = _usage_counts(configuration, session)
    return PilotServices(
        configuration=configuration,
        cookie_keys=cookie_keys,
        sign_in=SignInService(
            identity_provider=identity_provider, self_service=self_service, audit=audit, clock=_now
        ),
        account_page=AccountPageService(
            identity_provider=identity_provider,
            self_service=self_service,
            audit=audit,
            clock=_now,
            authenticator_issuer=configuration.authenticator_issuer,
        ),
        search_index=search_index,
        access_audit=access_audit,
        card_download=CardDownloadService(
            search_index=search_index,
            seasons=seasons,
            writer=lambda sources: DocxEvidenceFileWriter(snapshots=sources, parser=parser, base=base),
            source_stores=source_store,
            access_audit=access_audit,
            parser_version=parser.parser_version,
            profile_version=parser.profile_version,
            clock=_now,
            card_cap=configuration.download_card_cap,
            source_xml_bytes=configuration.download_source_xml_bytes,
            document_size=declared_document_bytes,
        ),
        landscape=LandscapeShelf(
            S3EvidenceObjectStore(bucket=configuration.evidence_bucket, client=s3),
            prepare=render_bundle,
            clock=_now,
            earlier=S3EarlierReports(
                bucket=configuration.evidence_bucket,
                client=s3,
                threads=ThreadPoolExecutor(TOPIC_ROWS_AT_ONCE, thread_name_prefix="tub-earlier-topics"),
            ),
        ),
        landscape_topic_names=cache(
            partial(landscape_topic_names, configuration.cut_files / ARGUMENT_TAXONOMY_FILE)
        ),
        openev_camp_words=load_camp_aliases().openev_words,
        clock=_now,
        seasons=seasons,
        cutting=_cutting(configuration, audit, session),
        usage=_usage(counts, audit),
        requests=_requests(configuration, audit, session),
        reviews=_reviews(configuration, counts, audit, session),
    )


def _usage_counts(configuration: PilotConfiguration, session: AwsSession) -> DynamoDbUsageCounts | None:
    """The counts in the table the function was given, or None while it was given none."""
    if configuration.activity_table is None:
        return None
    return DynamoDbUsageCounts(
        partial(build_activity_client, region=configuration.region, session=session),
        table=configuration.activity_table,
    )


def _usage(counts: DynamoDbUsageCounts | None, audit: AuditSink) -> UsageServices | None:
    """The counts of how the site is used, or None while there are none. The first connection is opened on a
    thread of its own while the app goes on starting."""
    if counts is None:
        return None
    counting = UsageCounting(store=counts, clock=_now)
    counting.connect()
    return UsageServices(counting=counting, page=SiteUsage(counts=counts, audit=audit, clock=_now))


def _requests(
    configuration: PilotConfiguration, audit: AuditSink, session: AwsSession
) -> RequestServices | None:
    """Debaters' feature requests, or None while the function was not told that it may keep them. Its client
    is built when the first one is sent or read."""
    if configuration.activity_table is None or not configuration.feature_requests:
        return None
    store = DynamoDbFeatureRequests(
        partial(build_dynamodb_client, region=configuration.region, session=session),
        table=configuration.activity_table,
    )
    return RequestServices(
        sending=RequestSending(store=store, clock=_now),
        coachs=CoachsRequests(store=store, audit=audit, clock=_now),
    )


def _reviews(
    configuration: PilotConfiguration,
    counts: DynamoDbUsageCounts | None,
    audit: AuditSink,
    session: AwsSession,
) -> ReviewServices | None:
    """Debaters' reviews of the site, or None while the function was not told that it may keep them. Whether
    to ask is read over the counts' own connection, which is open already, because a page waits for it."""
    if configuration.activity_table is None or counts is None or not configuration.reviews:
        return None
    store = DynamoDbReviews(
        partial(build_dynamodb_client, region=configuration.region, session=session),
        table=configuration.activity_table,
    )
    asker = DynamoDbReviewAsker(counts, table=configuration.activity_table)
    return ReviewServices(
        asking=ReviewAsking(store=asker, days=counts, clock=_now),
        answering=ReviewAnswering(store=store, clock=_now),
        coachs=CoachsReviews(store=store, audit=audit, clock=_now),
    )


def _cutting(configuration: PilotConfiguration, audit: AuditSink, session: AwsSession) -> Cutting | None:
    """Web cutting over the names the function was given, or None while it was given none. Each of its clients
    is made by the first page that needs it (`v1-e39-t44`)."""
    names, caps = configuration.cut_jobs, WEB_CUT_CAPS.get(configuration.environment)
    if names is None or caps is None:
        return None
    region, choices = configuration.region, CutChoiceFiles(configuration.cut_files, clock=_now)
    jobs = DynamoDbCutJobStore(
        on_first_use(lambda: build_dynamodb_client(region=region, session=session)), table=names.table
    )
    results = S3CutResultStore(
        on_first_use(lambda: build_result_bucket_client(region=region, session=session)),
        bucket=names.result_bucket,
    )
    service = CutJobService(
        jobs=jobs,
        results=results,
        worker=LambdaCutWorkerStarter(
            on_first_use(lambda: build_lambda_client(region=region, session=session)),
            function=names.worker_function,
        ),
        audit=audit,
        clock=_now,
        caps=caps,
        choices=choices,
    )
    students = StudentCuts(jobs=jobs, results=results, audit=audit, clock=_now)
    stops = CutStops(jobs=jobs, audit=audit, clock=_now)
    dev = None
    if configuration.cut_dev_table is not None:
        dev = DynamoDbTeamMonths(
            on_first_use(lambda: build_team_months_client(region=region, session=session)),
            table=configuration.cut_dev_table,
        )
    spending = TeamSpending(
        jobs=jobs, audit=audit, clock=_now, environment=configuration.environment, dev=dev
    )
    return Cutting(
        jobs=service, may_cut=may_cut, students=students, stops=stops, spending=spending, choices=choices
    )


def _open_index(path: Path, index_id: str) -> SqliteSearchIndexReader:
    """One checked index file, opened read-only and immutable."""
    return SqliteSearchIndexReader(path, index_id=index_id)
