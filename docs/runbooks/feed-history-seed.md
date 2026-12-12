<!-- docs-index: The one-time seed of the publisher feeds' thirty-day history (`feeds seed`): when to run it, the command, how long it takes, how to read its per-feed rows, and the warm-up search after it -->
# Runbook: seeding the feed history

Searches keep every entry a configured publisher feed serves for thirty days, in the data directory's
`feed_history/`, and match against those kept entries as well as the feed's current read. The Google
News headline match reads the same entries (`v1-e07-t28`). A history only grows from the day it
starts, so `debate-research feeds seed` fills it once, reading back up to thirty days of each feed:

* A feed whose topic file names `paging_parameter: paged` (WordPress's documented feed paging) is read
  page by page, `?paged=2`, `3`, and so on. It stops at a page holding an entry over thirty days old, an
  empty page, a refused page (WordPress answers `404` past its last page), a page that repeats one
  already read (the feed ignores the parameter), a page robots.txt disallows, or 100 pages.
* Every other feed gives its current read.
* Each site's robots.txt is read first, and a page it disallows is never asked for. There is one request
  at a time, `http.per_host_interval_seconds` apart (2 seconds on dev). Nothing but the configured feed
  URLs, their paged forms and robots.txt is fetched, and no article is.

The history is local to the machine and never uploaded. Running the seed again is harmless: it keeps
one copy of each entry, the newest.

## When

Once per machine that searches, after a build with `feeds seed` is installed, and again after the
history directory is lost. A topic file that gains feeds can be seeded alone with `--topic`.

## The seed, then a warm-up search

This block takes about 5 to 15 minutes for the 27 military AI feeds: about 200 requests at two seconds
each, most of them older pages of the twelve paged feeds. It stops with a plain message if a `DEBATE_`
setting is left in the shell. It writes only the dev data directory's `feed_history/`, and then the
search adds one stored search and refreshes the feed cache, as any search does.

```bash
if env | grep -q '^DEBATE_'; then echo "Stop: a DEBATE_ setting is set in this shell. Open a new terminal and paste again."; else DEBATE_ENV=dev debate-research feeds seed --topic military-ai && DEBATE_ENV=dev debate-research search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --providers google_news,rss; fi
```

## Reading the rows

The seed prints one row per feed, with counts only: `Pages` read, entries `Read`, entries `Kept`
within thirty days, `Days reached` back to the oldest dated entry kept, and why it `Stopped`.

* `reached thirty days`: the feed's thirty days are in. This is the hoped-for row for a paged feed, and
  it also appears for an unpaged feed whose single read already reaches back that far.
* `page refused (HTTP 404: …)`: a WordPress feed ran out of pages before thirty days. `Days reached`
  says how far back it got.
* `repeated page`: the feed ignored `?paged`, so only its current read was taken. If a feed shows this,
  its `paging_parameter` is worth removing from the topic file.
* `not paged`: no paging parameter, so the current read only.
* `robots disallows page` or `feed refused by robots (…)`: robots.txt kept the seed off the next page
  or the whole feed. That feed is left as it is.
* `feed failed (…)`: the feed itself did not answer. Its history is unchanged; the next search reads it
  as usual.
* `page limit`: 100 pages were read, which is unusual. `Days reached` says how far back it got.

The search afterwards matches against what was seeded. Its Google News items are matched by headline
against the kept entries too, so no separate warm-up is needed after a seed.
