"""The coach's `tub users` commands, as use cases (ADR-0019 (d), The account lifecycle).

* `add`: create (invitation suppressed), add to the role's group, and to `email-second-factor` if
  asked. Audit action `account-added`.
* `list`: list every account with its groups. `accounts-listed`, with the count.
* `reset`: a new temporary password, remove the authenticator, sign out everywhere.
  `account-reset`.
* `disable`: sign out everywhere, then disable. `account-disabled`.
* `enable`: enable. `account-enabled`.
* `cutting`: add to or remove from `card-cutting`, which is what lets a student cut cards on the tub
  (ADR-0021 (3)). `card-cutting-allowed` or `card-cutting-withdrawn`. `add` can do it too.
  A coach's stop on the site (`v1-e42-t24`) is apart from that grant, and a student cuts only with the one
  and without the other. Giving the grant reads the stop first and says if one stands. It ends it only when
  asked to, with `student-cutting-given-back`; taking the grant back does not touch it. `list` says it too.
* `email-second-factor`: add to or remove from that group. `email-second-factor-allowed` or
  `email-second-factor-withdrawn`.

`remove` is :mod:`debate_core.application.tub.removal`'s, since it also deletes the account's cuts.

Every command checks the username first, so an email-shaped name is refused before the pool is
asked anything. Each writes one audit record (`add` with cutting writes two, and so does `cutting` that also
ends a stop), after the change it
records, holding the account's subject and no name. A temporary password is generated here, handed to
the directory and returned once in an :class:`IssuedPassword` for the command to print; it is in no
record and no error.

`disable` signs the account out before it changes it, so that every open session
fails its next revalidation and ends within five minutes (ADR-0019 (d), Revalidation).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime

from debate_core.application.errors import StoreError
from debate_core.application.ports.cut_jobs import CoachCutGiver
from debate_core.application.ports.tub import AccountDirectory, AuditSink, DirectoryAccount, GroupNotFound
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import (
    CARD_CUTTING_GROUP,
    EMAIL_SECOND_FACTOR_GROUP,
    Role,
    TemporaryPassword,
    generate_temporary_password,
    parse_username,
    role_from_groups,
)

__all__ = ["AccountAdministration", "AccountSummary", "IssuedPassword", "account_change", "summary_of"]

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class AccountSummary:
    """One line of `tub users list`: the username, the role and the grant, and nothing else."""

    username: str
    role: Role | None
    cutting: bool = False
    """Whether the coach gave the account cutting. A coach's own account needs no grant."""
    stop_known: bool = False
    """Whether it was looked up if a coach stopped the account's cutting on the site (`v1-e42-t24`)."""
    stopped_since: datetime | None = None
    """Since when such a stop stands; None when none does, or when that was not looked up."""


@dataclass(frozen=True, slots=True)
class IssuedPassword:
    """What `add` and `reset` return: the one place a temporary password leaves this module."""

    username: str
    role: Role | None
    temporary_password: TemporaryPassword


class AccountAdministration:
    """The coach's account commands over one pool, each written to the audit log."""

    def __init__(
        self,
        *,
        directory: AccountDirectory,
        audit: AuditSink,
        clock: Callable[[], datetime],
        stops: Callable[[], CoachCutGiver],
        new_password: Callable[[], TemporaryPassword] = generate_temporary_password,
    ) -> None:
        """`stops` opens the job table, and is asked only by :meth:`list` and by giving cutting: the other
        commands need nothing of it."""
        self._directory = directory
        self._audit = audit
        self._clock = clock
        self._stops = stops
        self._new_password = new_password

    def add(
        self, username: str, role: Role, *, email_second_factor: bool = False, cutting: bool = False
    ) -> IssuedPassword:
        """Create the account in `role`'s group and return its temporary password, shown once.

        `cutting` in a pool with no `card-cutting` group is refused before the account is made, so that
        none is left behind whose password was never shown.
        """
        name = parse_username(username)
        if cutting and not self._directory.has_group(CARD_CUTTING_GROUP):
            raise GroupNotFound(CARD_CUTTING_GROUP)
        password = self._new_password()
        subject = self._directory.create(name, password)
        self._directory.add_to_group(name, role.value)
        if email_second_factor:
            self._directory.add_to_group(name, EMAIL_SECOND_FACTOR_GROUP)
        if cutting:
            self._directory.add_to_group(name, CARD_CUTTING_GROUP)
        self._record(AuditAction.ACCOUNT_ADDED, account_subject=subject)
        if cutting:
            self._record(AuditAction.CARD_CUTTING_ALLOWED, account_subject=subject)
        return IssuedPassword(username=name, role=role, temporary_password=password)

    def list(self) -> list[AccountSummary]:
        """Every account's username and role, by username, and whether one that has cutting is stopped.

        When the stops can't be read the list is given all the same, with none of them known.
        """
        accounts = self._directory.list_accounts()
        self._record(AuditAction.ACCOUNTS_LISTED, count=len(accounts))
        given = [account for account in accounts if CARD_CUTTING_GROUP in account.groups]
        since: dict[str, datetime | None] = {}
        try:
            if given:
                stops = self._stops()
                since = {account.username: stops.stopped_since(account.subject) for account in given}
        except StoreError as problem:
            logger.warning("whether cutting is stopped could not be read: %s", type(problem).__name__)
        return sorted(
            (
                replace(
                    summary_of(account),
                    stop_known=account.username in since,
                    stopped_since=since.get(account.username),
                )
                for account in accounts
            ),
            key=lambda summary: summary.username,
        )

    def reset(self, username: str) -> IssuedPassword:
        """A new temporary password, the authenticator removed and every session ended."""
        account = self._account(username)
        password = self._new_password()
        self._directory.set_temporary_password(account.username, password)
        self._directory.remove_authenticator(account.username)
        self._directory.sign_out_everywhere(account.username)
        self._record(AuditAction.ACCOUNT_RESET, account_subject=account.subject)
        return IssuedPassword(
            username=account.username, role=role_from_groups(account.groups), temporary_password=password
        )

    def disable(self, username: str) -> AccountSummary:
        """Sign the account out everywhere, then disable it. Reversible with :meth:`enable`."""
        account = self._account(username)
        self._directory.sign_out_everywhere(account.username)
        self._directory.disable(account.username)
        self._record(AuditAction.ACCOUNT_DISABLED, account_subject=account.subject)
        return summary_of(account)

    def enable(self, username: str) -> AccountSummary:
        """Let a disabled account sign in again."""
        account = self._account(username)
        self._directory.enable(account.username)
        self._record(AuditAction.ACCOUNT_ENABLED, account_subject=account.subject)
        return summary_of(account)

    def give_cutting(self, username: str, *, end_stop: bool = False) -> AccountSummary:
        """Let the account cut cards on the tub. The tub learns it within five minutes.

        The summary says whether a stop a coach made on the site stood before this. It stands after it too,
        and the account can't cut, unless `end_stop` ends it. When that can't be read nothing is changed.
        """
        account = self._account(username)
        stops = self._stops()
        since = stops.stopped_since(account.subject)
        self._directory.add_to_group(account.username, CARD_CUTTING_GROUP)
        self._record(AuditAction.CARD_CUTTING_ALLOWED, account_subject=account.subject)
        if end_stop and since is not None:
            self._record(AuditAction.STUDENT_CUTTING_GIVEN_BACK, account_subject=account.subject)
            stops.give_cutting_back(account.subject, at=self._clock())
        return replace(summary_of(account), stop_known=True, stopped_since=since)

    def take_cutting_back(self, username: str) -> AccountSummary:
        """Take the grant back, which the tub learns within five minutes. A stop is left as it is."""
        account = self._account(username)
        self._directory.remove_from_group(account.username, CARD_CUTTING_GROUP)
        self._record(AuditAction.CARD_CUTTING_WITHDRAWN, account_subject=account.subject)
        return summary_of(account)

    def set_email_second_factor(self, username: str, *, allowed: bool) -> AccountSummary:
        """Allow or withdraw a verified email as this account's only second factor."""
        account = self._account(username)
        if allowed:
            self._directory.add_to_group(account.username, EMAIL_SECOND_FACTOR_GROUP)
            action = AuditAction.EMAIL_SECOND_FACTOR_ALLOWED
        else:
            self._directory.remove_from_group(account.username, EMAIL_SECOND_FACTOR_GROUP)
            action = AuditAction.EMAIL_SECOND_FACTOR_WITHDRAWN
        self._record(action, account_subject=account.subject)
        return summary_of(account)

    def _account(self, username: str) -> DirectoryAccount:
        return self._directory.get(parse_username(username))

    def _record(
        self, action: AuditAction, *, account_subject: str | None = None, count: int | None = None
    ) -> None:
        self._audit.record(account_change(action, self._clock(), account_subject, count=count))


def account_change(
    action: AuditAction, time: datetime, account_subject: str | None = None, *, count: int | None = None
) -> AuditRecord:
    """One of the coach's commands, as its audit record."""
    return AuditRecord(
        time=time, action=action, actor_role=Role.COACH, account_subject=account_subject, count=count
    )


def summary_of(account: DirectoryAccount) -> AccountSummary:
    return AccountSummary(
        account.username, role_from_groups(account.groups), cutting=CARD_CUTTING_GROUP in account.groups
    )
