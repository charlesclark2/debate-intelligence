<!-- docs-index: Keeping the search providers' keys and the contact email in ~/.debate-research/<env>.env, so live searches run from any folder -->
# Provider keys and the contact email: the per-user file

`debate-research search` asks Crossref, OpenAlex, GovInfo and the other discovery providers. A few
of them work better, or at all, with a credential of your own:

| Variable | What it does without it |
|---|---|
| `DEBATE_PROVIDERS__CONTACT_EMAIL` | Crossref serves you from its public pool, one query a second instead of three, so a long search can leave some of its Crossref queries unasked. |
| `DEBATE_PROVIDERS__OPENALEX_API_KEY` | OpenAlex answers keyless, with a lower daily allowance. |
| `DEBATE_PROVIDERS__API_DATA_GOV_KEY` | Neither GovInfo nor CRS is asked: the one key asks both. It is free from api.data.gov. CRS also needs its catalog on this machine: see [CRS reports: the same key, and a catalog](#crs-reports-the-same-key-and-a-catalog). |
| `DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY` | Semantic Scholar is not asked. Each student needs a key of their own, because Semantic Scholar throttles requests without one. Both profiles enable Semantic Scholar, so without a key a search names it `not configured` with the cure, request a key through the form on Semantic Scholar's API page (semanticscholar.org/product/api), and does not count it as partial. A search that names it with `--providers` gives the same cure and is partial; one that has no other provider to ask exits `1`, and its message names Semantic Scholar with the cure too (`v1-e07-t23`), with no hint after it telling you to enable a provider that is already enabled (`v1-e07-t24`). See [Semantic Scholar: your own key](#semantic-scholar-your-own-key). |

**When a provider is held.** A provider that answers `429` is asking us to slow down, and a search
then holds it back (`v1-e07-t22`). Crossref and Semantic Scholar are asked a refused query once more when
the hold ends in time (`v1-e43-t12`). When a query stays unanswered, the footer
names the provider `rate limited`, and the search is partial (exit `6`), or failed (`3`) when no other
provider answered. The hold lasts as long as the provider's `Retry-After` says, or else 2 seconds,
doubling with each `429` in a row up to a minute; a search a little later asks it again.

None of them goes in a committed file. Since `v1-e41-t22` each machine keeps them in one file of its
own, `~/.debate-research/dev.env` for the dev environment and `~/.debate-research/prod.env` for
prod, beside each environment's data folder. Every command reads it, whatever folder you run it in,
so live searches no longer have to be run from the one folder whose `.env` holds the keys (until
now, `~/Documents/debate/crossref-smoke`). No command writes it: you do, with the steps below.

## The rules the file follows

* **Those names only:** the four credentials, and the Claude API key as well,
  `DEBATE_PROVIDERS__ANTHROPIC_API_KEY` (in `dev.env` since `v1-e05-t25`, in `prod.env` since `v1-e09-t50`). Only the
  coach needs one, and prod's is a key of its own, made only when a prod route is ready to use it: the steps are in
  [the Claude API runbook](../runbooks/claude-api-provider.md#the-api-key-anthropic_api). Any other line is
  refused, by the file's name and the line's number, and the command stops until it is fixed. That includes `DEBATE_ENV` and the OpenCaselist token:
  the token is kept by `debate-research caselist auth login`, never in this file. A line with no
  `=`, or whose name is not a setting name, is named by its line number alone, because it could be a
  pasted key. A name written twice is refused with both line numbers. No message ever shows a value.
* **Only you may have any permission on it** (`chmod 600`). If your group or anyone else can read
  or change it, it is not read at all, and every command that loads settings stops with the
  `chmod` that fixes it. An editor that saves by replacing the file can reset this; the message
  says so the next time you run a command. Windows cannot say who may read a file, so there the
  file is refused and the keys go in environment variables instead.
* **A key exported in your shell, or left in a `.env`, wins over the file.** The order, highest
  first, is: a command-line flag, a `DEBATE_*` variable exported in your shell, the `.env` of the
  checkout you run in (or, outside a checkout, of the folder you run in), this file, the
  environment's profile, the built-in defaults. So an old key left in a checkout's or a folder's
  `.env` is the one used there, and the file's is not. `debate-research config show` says which
  won: its Source column reads `user-env:~/.debate-research/dev.env` for the file,
  `dotenv:<path>` for a `.env`, and `env:DEBATE_...` for an exported variable. A variable exported
  empty also wins, which is how to force Crossref's public pool for one command.
* **The `test` environment never reads it.**

## CRS reports: the same key, and a catalog

`DEBATE_PROVIDERS__API_DATA_GOV_KEY` asks two providers: GovInfo, and `crs`, the Congressional Research
Service's reports through the Congress.gov API. There is no second key to get. The operator's is in
`~/.debate-research/dev.env`, not in a checkout's `.env`, so a dev search finds it from any folder.

Only the dev profile enables `crs`, since its live smoke passed on 2026-12-22 (`v1-e07-t34`); prod follows
with the next promotion. Only a search on a topic that lists CRS asks it, today
`--topic ld-2027-jan-feb-military-ai`.

**Fill the catalog once on each machine.** The API has no keyword search, so CRS is searched in a catalog
of its reports' titles kept in the environment's data folder. This fills it, in about a minute or two, and
later runs fetch only what changed:

```bash
DEBATE_ENV=dev debate-research crs refresh
```

**Before searching new words, read their reports ahead.** Congress.gov can take over 10 seconds the first
time it is asked for a report, longer than a search waits, so a first search usually leaves new reports out.
This catches the catalog up, then reads and keeps every report the words match:

```bash
DEBATE_ENV=dev debate-research crs refresh --details "missile defense"
```

Use the words you will search for. It took 22.5 seconds for 19 reports on 2026-12-22. If any report failed it
exits `3`; run it again to pick those up. In a source checkout, put `uv run` in front of `debate-research`.

**Without the key or the catalog,** the search goes on without CRS, does not count it as partial, and names
it in the footer: `crs: not configured`, with what is missing and `debate-research crs refresh` as the cure.
**When Congress.gov is too slow to catch the catalog up,** the search uses the catalog as it is, is partial
(exit `6`), and says so in the footer with the date the catalog is updated through.

## Semantic Scholar: your own key

Both profiles enable Semantic Scholar: dev since its keyed smoke passed on 2026-12-02 (`v1-e07-t20`),
and prod since `v1-e07-t26`. It is asked only with a key, and each student needs their own:

* **Without a key, Semantic Scholar refuses.** A request with no key comes from the pool every keyless
  caller shares, and on 2026-12-02 it was answered `429`, "Too Many Requests. Please wait and try again
  or apply for a key for higher rate limits", as every keyless request was in the operator's smoke of
  2026-11-11. So this tool does not ask Semantic Scholar without a key. A search says so in its footer
  and goes on with the other providers, complete:

  ```text
  semantic_scholar: not configured: not counted as partial: no Semantic Scholar key (DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY); request one through the form on Semantic Scholar's API page, semanticscholar.org/product/api
  ```

  `doctor --providers` says the same on Semantic Scholar's row: `no Semantic Scholar key: Semantic
  Scholar not asked`, with the cure.
* **Apply for a key** through the form on Semantic Scholar's API page,
  [semanticscholar.org/product/api](https://www.semanticscholar.org/product/api). Semantic Scholar
  sends the key by email.
* **Put it in your per-user file**, never in a committed file or on a command line: one line in
  `~/.debate-research/dev.env`, and in `~/.debate-research/prod.env` for prod, written as in
  [On a machine that has no keys yet](#on-a-machine-that-has-no-keys-yet):

  ```text
  DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY=<your key>
  ```

  Then `doctor --providers`, run as in [Checking which credentials are used](#checking-which-credentials-are-used),
  reads `Semantic Scholar | API key set (user-env:~/.debate-research/dev.env): asked at one request
  every 2 seconds`.
* **What a key gives: one request a second, asked at half that.** One request a second, across all
  of Semantic Scholar's endpoints, is the rate it publishes for a key. Going over it can get a key
  suspended, so this tool asks one query every 2 seconds, one at a time, over HTTPS (`v1-e43-t12`). At
  one every 1.1 seconds Semantic Scholar refused more than half of a find's queries, and why is not known
  yet. A search of one query is asked at once. An expanded search asks its queries 2
  seconds apart, and any whose answer could not come before the search's 15 seconds are over come back not
  asked: the footer then names
  Semantic Scholar `partial`, with `not asked: the pace is 1 query every 2 seconds`, and the search
  exits `6`. Those are the expanded search's later queries; what Semantic Scholar answered for the
  earlier ones is kept. A `429` with a key is held, as above.

## A removed Semantic Scholar setting is refused

`DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP` is removed (`v1-e07-t26`). A per-user file, a `.env`,
a profile or an exported variable that still sets it, to any value, stops every command that loads
settings, with a message that names the setting, says where it came from and gives the cure. In the
per-user file:

```text
~/.debate-research/dev.env line 2: DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP was removed: Semantic Scholar is asked over HTTPS only. Delete the line.
```

Delete that line, save, and run the command again. If it came from your shell instead, the message says
to unset the variable, and to delete the line that exports it if a startup file has one.

## On a machine that has no keys yet

Create the file, empty and private. This block makes no change if the file is already there.

```bash
mkdir -p ~/.debate-research
test -e ~/.debate-research/dev.env || (umask 077 && touch ~/.debate-research/dev.env)
chmod 600 ~/.debate-research/dev.env
nano ~/.debate-research/dev.env
```

In the editor, write one line for each credential you have, with your own address and keys where
these placeholders are, then save and quit (Ctrl-O, Enter, Ctrl-X):

```text
DEBATE_PROVIDERS__CONTACT_EMAIL=you@example.org
DEBATE_PROVIDERS__OPENALEX_API_KEY=<your key>
DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY=<your key>
DEBATE_PROVIDERS__API_DATA_GOV_KEY=<your key>
```

For prod, do the same with `~/.debate-research/prod.env`. Then check it as in
[Checking which credentials are used](#checking-which-credentials-are-used).

## Moving the keys out of the smoke folder

On the operator's Mac the keys are in `~/Documents/debate/crossref-smoke/.env`. This block copies
only the lines that set the four names into `~/.debate-research/dev.env`, created private, and
prints how many lines it copied and never what they say. It does nothing, and says why, if a
`DEBATE_` variable is set in the shell (it would win over the file and make the check below
misleading) or if the file already exists (it never overwrites one).

```bash
if env | grep -q '^DEBATE_'; then
  echo "STOP: a DEBATE_ variable is set in this shell. Open a new terminal, or unset it, then paste this block again."
elif [ -e ~/.debate-research/dev.env ]; then
  echo "STOP: ~/.debate-research/dev.env already exists, and this block never overwrites it."
else
  mkdir -p ~/.debate-research
  (umask 077 && grep -E '^(export[[:space:]]+)?DEBATE_PROVIDERS__(CONTACT_EMAIL|OPENALEX_API_KEY|SEMANTIC_SCHOLAR_API_KEY|API_DATA_GOV_KEY)=' ~/Documents/debate/crossref-smoke/.env > ~/.debate-research/dev.env)
  chmod 600 ~/.debate-research/dev.env
  echo "copied $(wc -l < ~/.debate-research/dev.env | tr -d ' ') credential lines into ~/.debate-research/dev.env"
fi
```

It should say it copied one line for each credential the smoke folder's `.env` had, two or three
on the operator's Mac. `copied 0` means none of the four names was found there: look at the
smoke folder's `.env` in an editor rather than printing it. The smoke folder's own `.env` is left as
it was; commands run inside that folder go on using its copy, which `config show` names as
`dotenv:`.

## Checking which credentials are used

Run these from your home folder, where no checkout's `.env` can win over the file. Neither prints a
value: `config show` masks each credential as `***`, and `doctor --providers` names only where each
came from. In a source checkout, put `uv run` in front of each command.

```bash
cd ~
debate-research config show | grep -E 'providers\.(contact_email|openalex_api_key|semantic_scholar_api_key|api_data_gov_key)'
debate-research doctor --providers
```

Each credential you wrote should show `***` and the source `user-env:~/.debate-research/dev.env`,
and the `Credentials file` row should say `~/.debate-research/dev.env: read`. A provider without
its credential says what a search does without it, for example `Crossref | no contact email:
Crossref's public pool` or `GovInfo | no GovInfo key: GovInfo not asked`; `doctor --providers`
never fails for that. On dev, `CRS (Congress.gov)` has a row too, from the same key. With the key set it
says that `debate-research crs refresh` fills the catalog, but it does not check that you have run it.
Semantic Scholar's row without a key reads `Semantic Scholar | no Semantic Scholar key: Semantic Scholar
not asked`, with the cure. If a command stops instead, its message names the file, the line and the fix.

To check prod's file, put `DEBATE_ENV=prod` in front of each command: `DEBATE_ENV=prod
debate-research doctor --providers`.
