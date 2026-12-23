"""The hosts a link may not lead to: the list, and how a host is matched against it (`v1-e42-t02`)."""

from __future__ import annotations

import pytest

from debate_core.domain.refused_link_hosts import REFUSED_LINK_HOSTS, is_refused_link_host


@pytest.mark.parametrize(
    "host",
    [
        "opencaselist.com",
        "api.opencaselist.com",
        "opencaselist.paperlessdebate.com",
        "openev.debatecoaches.org",
        "hspolicy.debatecoaches.org",
        "tabroom.com",
        "www.tabroom.com",
        "docs.tabroom.com",
        "wfbdebate.com",
        "tub.wfbdebate.com",
        "auth.tub.wfbdebate.com",
        "wfbdebate.org",
        "www.wfbdebate.org",
        "TabRoom.COM",
        "wfbdebate.com.",
        "Tub.WFBdebate.com.",
    ],
)
def test_a_named_host_and_every_subdomain_of_it_is_refused(host: str) -> None:
    assert is_refused_link_host(host)


@pytest.mark.parametrize(
    "host",
    [
        "notwfbdebate.com",
        "wfbdebate.com.example.org",
        "wfbdebate.net",
        "mytabroom.com",
        "tabroom.co",
        "tabroom.com-news.example.org",
        "paperlessdebate.com",
        "com",
        "org",
        "",
        "news.example.org",
    ],
)
def test_a_host_that_only_resembles_one_is_not_refused(host: str) -> None:
    assert not is_refused_link_host(host)


def test_no_host_is_refused_by_an_empty_list() -> None:
    assert not any(is_refused_link_host(host, ()) for host in REFUSED_LINK_HOSTS)
