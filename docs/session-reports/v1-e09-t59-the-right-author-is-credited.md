# Session report: v1-e09-t59-the-right-author-is-credited

| | |
|---|---|
| Task | `v1-e09-t59-the-right-author-is-credited` — A cite credits the people who wrote the source, or the organization that did |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t59-the-right-author-is-credited.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t59-the-right-author-is-credited.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t59-the-right-author-is-credited` |
| Session status | IN PROGRESS: built and counted. ac5 waits for the operator's two recordings. |

## Summary

**Built as ruled, and the counts are the proposal's: 3 of the 43 cards, with no final author changed, and 2, 1 and 7 of the 120 dev sources.**
No right author changed.

**Both of the coach's cards now get the right author from their stored pages, unverified.** The article's card names its two authors, with both
bios shown to the model. The open letter's card names its organization, with a note asking the coach to check it, if the model names nobody.

Still open: the operator's [two blocks](#operator-follow-ups), which ac5 needs. Nobody has cut the two cards with this build yet.

## The PM's rulings, 2026-12-26

On the proposal below, as committed at `9f03d6a`. Where the two differ, these win.

1. **The author line wins when it and the metadata share nobody: yes, unverified,** with these limits.
   * The line sits with the article's own title, before its text. An element classed "author" elsewhere, such as a related article's or a
     sidebar's, is not an author line for this rule, even where today's byline reader takes it.
   * Every name on it reads as a full name of a person. If one does not ("Staff", a date, a link's text), the line does not win and today's
     result stands.
   * The same surname in both counts as sharing somebody, so a nickname or an initial never makes them look like two people.
   * Crossref and arXiv's abstract page still come first.
2. **The article's card becomes UNVERIFIED: yes.**
3. **Metadata names more people than the line: yes,** keep them all, unverified, and drop only one the page itself labels as editor.
4. **An organization as author: yes to the four conditions, never verified,** with three additions.
   * The rule fires only when `cite.choose` was asked, gave a usable answer and named nobody. Where the step is off or fails, as on the web
     worker today, the author stays empty as now.
   * If the title says whose statement it is ("by", "from", "of", or a possessive), that has to be this organization. A person's statement or
     another body's statement on this site is never credited to the site.
   * "Position" counts only as a kind of document, such as "position paper", "position statement" or "our position", not as any use of the
     word. A publisher typed as a news organization makes it a news page.
5. **The title or initials may tie the organization to its statement: yes,** but the title is read after the site's name has been dropped from
   its end. Otherwise every "Title | Site" would pass. Initials are three or more capitals standing as their own word.
6. **Drop the site's name from the end of a title: yes,** only when what follows the last separator is exactly the cite's publication, the
   separator is "|", "·" or a dash with a space on each side (never a colon or a hyphen inside a word), and something is left. `raw` keeps the whole.
7. **Leave the journal's name and the letter's date to the coach: yes.**
8. **The wording as written, and `cite.choose` stays at 1.1.0: yes.** "Author at" a site is not shown to the model and is refused as a credential.
9. **Account names such as "admin": a separate task,** which the PM files. Not built here.

## What was built

| Rule | Where, in `debate_core` |
|---|---|
| The line under the title that names the authors, and whom the page labels its editor | `retrieval/author_line.py` (new) |
| Whether a page is an organization's own statement, and who signs it | `retrieval/own_statement.py` (new) |
| Which of them the cite takes, always unverified | `application/credited_authors.py` (new) |
| The page's own lines, without menus, sidebars and boxes about other articles | `retrieval/citation_harvest.py` |
| The title without the site's name; both of two authors in the short cite | `application/citation_service.py` |
| "Author at" a site neither shown nor accepted; signers neither offered nor accepted | `retrieval/author_notes.py`, `application/cite_choice.py` |
| "26 authors. Credentials are looked for only for the first three." | `application/card_service.py`, `debate_cli`'s `cut_presenter.py` |

In `--json` that line is `credentials_limit`, with the number of authors and 3. The cite and the .docx never carry it.

**The count found a fault the made-up pages had not.** On the article's real page, a linked heading naming the journal's issue stands between the
title and the authors. The code took it for another article's title and stopped, so the editor stayed. A test now has that shape. It failed first.

## The counts, with the final rules

Measured offline on the stored pages, with yesterday's code against today's. No model was called.

**Authors that differ from today:**

| Rule | The 43 cards | The 120 dev sources |
|---|---|---|
| The author line, before the model step | ld-006, ld-017, policy-002 | `01MA6JC42PCHSW7VKBTM7Q4E2C`, `01MADYNYJMPGXXPWFGYFEYDTGK` |
| An organization's own statement, if the model names nobody | none | `01MAGYE4K8X78J3C2FSYP45P2B` |

* **On the three cards, today's final author is already right,** because the model corrects the metadata. The new rule gives that same author, the
  coach's gold one, before the model is asked.
* **The article's card and the open letter's card** also change, as the Summary says. Neither is one of the 120.

**Titles that differ from today:** none of the 43. On the dev sources, 7, each losing only the site's name:
`01MA37MJSR24FMP2HRC9FA5XSP`, `01MA38STDQ63NWW19ZMZ3F8Y9E`, `01MA7G9D80XPFR1182VMYP09TC`, `01MA7H2VPCG4S81HC8C49YR6GS`, `01MADXJQ6QWHY1MTSQ00XZAW7K`,
`01MADYYKE9ZT20XC4SSEP89E33`, `01MAGY7YV30WGA4A067K88YDX1`. The open letter's title loses it too.

**Changed, but not an author or a title:**

* **The short cite names both of two authors** on cases 10 and 11 and on 12 dev sources.
* **The line about the first three authors** would show on cases 09 and 13 and on 7 dev sources.
* **What the model is shown** changes on ld-006, ld-017 and policy-002, and on none of the other 40 cards. So block A should make 3 calls. On the dev
  sources it also changes for the two above and for `01MADYW6FB2Y63W09FF9RYFRD7`, whose metadata names nobody and whose author line is now offered.

**The second set, replayed with the final code:** 0.931 as before, every field unchanged, integrity 0. The golden set cannot be replayed until block A
has recorded its three answers.

## The proposal

Written and ruled on before the build, and kept as it was ruled on.

### How it was measured

Scratch scripts outside the repository, with the network blocked and the Mac's dev store opened read-only. No model was called.

* **The 43 cards:** `v1-e09-t42`'s saved pages and answers. Replayed today, they give that task's scores again: 0.856 and 0.931.
* **The dev sources:** the 121 behind cards cut before 2026-12-25. One is the open letter, and the other 120 are the "120 dev sources"
  below. 13 of the 120 are pages of the second set too.
* **The limit for dev sources:** they have no saved `cite.choose` 1.1.0 answers. For them I can say what the rules would hand the model,
  not what it would answer.

### 1. The cause

**The article's card**

| | What I found | How I know |
|---|---|---|
| Who named the editor | The page's JSON-LD and its `author` meta tag, which is why the card was VERIFIED | Read, stored page |
| The author line | "Authors:" on one line under the title, and both real authors on the next. We read "By ..." lines and a few exact class names, and this is neither. | Read, stored page |
| The bios | One for each real author, with a current role, after the article's text. We look for bios only of names we already have. | Read, stored page |
| What the model was shown | One author candidate, the editor. The title of the editor's page on the site ("Author at" the site). A list of related articles. The last endnotes. Neither the author line nor a bio. | Rebuilt from the stored pages with today's code |
| What the model answered | It kept the editor, and wrote the credential from that page title | Inferred from the stored cite. The answer itself is not kept. The usage log shows one call and no repair. |
| That this person is the journal's editor | No stored page says so. The article's page and the person's own page only link to an editorial board. | Not confirmed. The rule below does not need it. |

**The open letter's card.** The page names no writer in its metadata, a byline or a bio, so there was no author to offer (read). It names two
people as contacts only. The model named nobody (inferred from the stored cite). The page's typed data names the organization as the
site's publisher, not as an author, so today's rule left the author empty.

**No page is missing,** so the operator has nothing to run for this.

### 2a. The rule for an editor

1. **Read one more form of author line:** "Author:", "Authors:" or "Written by:" under the title, with the names on that line or the next.
   Only the first author line counts. On one dev page a second "By" line belongs to someone who introduces the article.
2. **When the author line and the metadata share nobody, the author line's names are the cite's authors, unverified.** The metadata's names
   stay on the model's list. This also covers metadata that names an organization or an account.
3. **When they share somebody, that person stays.** A bio that says "editor" is never read as a reason to drop anyone. If the metadata names
   more people than the line, only one the page itself labels as editor ("Edited by", "Editor:") is dropped. The rest stay, unverified.
4. **"Author at" a site is never a credential.** That text is not shown to the model, and the check refuses it.

Crossref and arXiv's abstract page still come first, as now.

**What it changes**

| Set | Author changed by the rule | Effect |
|---|---|---|
| The 43 cards | **3:** ld-006, ld-017, policy-002 | **No final author changes.** The model already corrects all three. Now the rules get them right first. |
| The 120 dev sources | **2:** `01MA6JC42PCHSW7VKBTM7Q4E2C`, `01MADYNYJMPGXXPWFGYFEYDTGK` | Both name the wrong author today and would name the page's own. |
| The article's card | Yes | Its two authors, with a bio for each |

* **Part 3 changes no source:** on none of the 143 web pages measured does the metadata name more people than the author line.
* **Part 4 changes no request** on the 43. Few of the dev sources' author pages are saved, so there I cannot count it.
* **Four cards in the dev store are VERIFIED with those two wrong authors.** Stored cards do not change until they are cut again.

**What it will not catch.** An author line was found on 28 of those 143 pages. On the others nothing contradicts the
metadata. Reading more pages by any class name containing "author" is not safe: on one of the two dev pages above it picks up a related
article's writer.

### 2b. The rule for an organization

The organization becomes the author only when all four hold:

1. **Nobody is named** by the metadata, an author line, a bio or the model.
2. **The title says it is a statement:** an open or joint letter, a press release, a statement, a position or a communiqué. "Report" is not
   on the list, because a think tank's report with a missed byline looks the same.
3. **The page ties the organization to it.** Either typed data names it as the site's publisher, or the title holds its name or initials.
4. **It is not a news page,** by its typed data.

**It is never verified.** The page shows who published the statement, not who wrote it. The open letter's page says only that the organization
hosts it and checks its signatures. The card stays UNVERIFIED, and the reason says: "The page names no writer. The cite names the
organization that published it: check that it is theirs."

**Signers are never authors.** On such a page, names in a list of signers are not offered to the model. Today a signature at the end of a page
can be read as a byline. An organization that typed data names as the author still verifies, as now.

| Set | Changed | |
|---|---|---|
| The 43 cards | **0** | ld-009 is an organization's report in a PDF with no typed data. It keeps no author, and its score stays 0. |
| The 120 dev sources | **1:** `01MAGYE4K8X78J3C2FSYP45P2B` | An organization's position page, credited rightly |
| The open letter's card | Yes | The organization, unverified |

**Why it is this narrow:** 24 of the 120 have no author by any rule. At least 19 of those were written by people whose names we miss, and a
looser rule would credit their sites. Three more are an organization's own pages with no such word in the title, so they stay without an author:
`01MA37MJSR24FMP2HRC9FA5XSP`, `01MA38STDQ63NWW19ZMZ3F8Y9E`, `01MAGYJMFTJW69QM5QHDJWC9XS`.

### 3. The other faults on the two cards

| Fault | Can a rule mend it? | Why |
|---|---|---|
| The open letter's title ends in the site's name | **Yes** | When the title ends in a separator and exactly the cite's publication, drop that ending. It changes none of the 43, and 7 of the 120, all rightly ([ids](#the-seven-titles)). |
| The article's publication is the center, not its journal | **No** | The page never states the journal as this article's publication. The name is only in the site's menu and in endnotes. Left to the coach. |
| The open letter's date | **No** | The page's data and its visible "Published" line agree on the later date. The sentence about the announcement gives a day and month and no year, and a year may not be guessed. Left to the coach. |

#### The seven titles

`01MA37MJSR24FMP2HRC9FA5XSP`, `01MA38STDQ63NWW19ZMZ3F8Y9E`, `01MA7G9D80XPFR1182VMYP09TC`, `01MA7H2VPCG4S81HC8C49YR6GS`,
`01MADXJQ6QWHY1MTSQ00XZAW7K`, `01MADYYKE9ZT20XC4SSEP89E33`, `01MAGY7YV30WGA4A067K88YDX1`.

### 4. The "first three authors" line

In the table `cut` prints, as a row named "Authors":

> 26 authors. Credentials are looked for only for the first three.

In `--json`: `"credentials_limit": {"authors": 26, "first": 3}`.

* **Shown only for more than three people,** and only when that limit applied. Crossref can give credentials for every author, and then the
  line would be untrue.
* **"Looked for", not "given",** because one of the three may have none. The existing line then names them.
* It is not a warning, does not change the exit code, and never reaches the cite or the .docx.

**Two authors in the short cite** become "Ames and Birch 18". On the 43 that changes pf-024, pf-027 and cases 10 and 11. Before the model step,
12 of the 120 dev sources have two authors. Short cites are not scored, and our own .docx reader already accepts the form.

### 5. `cite.choose`

**No new version.** 1.1.0 already says that an editor is not the author. It failed because it was not shown the authors, and both rules are code.

| Recording | Calls | Cost |
|---|---|---|
| **1.1.0, only the changed requests:** ld-006, ld-017, policy-002, with `--model-mode fill` | 3 | about $0.01, or $0.03 if all three need a repair |
| The coach's two cards, cut again (ac5) | 2 cuts | about $0.20, which is what they cost on 2026-12-25 |
| *A new version, if you want one:* all 43 cards | 43 and repairs | about $0.17, as `v1-e09-t42`'s did |

## Questions

1. **Does the author line win over the metadata when they share nobody?** I recommend yes. It fixes the article's card and two dev sources, and
   changes no final author on the 43.
2. **Is it right that the article's card becomes UNVERIFIED?** I recommend yes. The spec's own rule requires it, and the coach then checks a right
   name instead of trusting a wrong one.
3. **When the metadata names more people than the author line, keep them all, unverified, unless the page labels one as editor?** I recommend
   yes. Our reading of the line may be cut short, and dropping a real author is worse. No measured page has this.
4. **Is an organization the author only under the four conditions, and never verified?** I recommend yes. The cost is that the open letter's card
   stays UNVERIFIED, and that ld-009 and three dev sources stay without an author.
5. **May a title or initials tie the organization to a statement, as well as typed data?** I recommend yes. It adds one dev source, rightly. With
   typed data alone, only the open letter changes.
6. **Drop the site's name from the end of a title when it is exactly the publication?** I recommend yes. The title stays verified, since the page
   states both parts, and `raw` keeps the whole.
7. **Leave the journal's name and the letter's date to the coach?** I recommend yes. No rule can mend either without guessing.
8. **Is the wording in part 4 right, and does `cite.choose` stay at 1.1.0?** I recommend yes to both.
9. **Account names as authors, such as "admin", are VERIFIED today when nothing contradicts them. Fix that here?** I recommend a separate task.
   The rules do it on 3 of the 120 (`01MA7FH9918R87AEZDX2JXC7NM`, `01MA7G8E4TVRXM5YH9MNSK4N09`, `01MADXVAXVXQ7356JPQ08QH6K1`); on the last two,
   the stored cards show that the model has since named people instead. A rule against one-word names would also unverify policy-014, whose author is right.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-right-author-is-credited` | Built; ac5 open | The plan has this one node |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the cause, the two rules, the counts, and a ruling | PASS | [The proposal](#the-proposal) and [the rulings](#the-pms-rulings-2026-12-26) |
| ac2: an editor in the metadata is not credited, and an author who edits stays | PASS | `test_credited_authors.py`, failing first |
| ac3: an organization's own statement is its own; no site is credited for a missed byline; no signer is an author | PASS | `test_credited_authors.py`, failing first |
| ac4: more than three authors is said, never in the cite or .docx; two authors are both named | PASS | `test_cut_command.py`, `test_citation_service.py`, failing first |
| ac5: no author gets worse on the 43 cards, integrity 0, and the coach's two cards name the right author | NOT RUN | The second set: PASS, by replay. The golden cards wait for block A, and the two cards for block B. |
| Node: `uv run pytest packages/debate_core/tests tests/evals -k "cite or citation or author"` | PASS | 1,962 passed, 2 expected failures, 16 s |

## Files changed

* **`packages/debate_core`:** the three new modules and the changes in the table above, with their tests.
* **`packages/debate_cli`:** the "Authors" row, `credentials_limit` in `--json`, and two end-to-end tests.
* **`tests/fixtures/citation`, `tests/integration`:** expected short cites that now name both of two authors, and one made-up press release's title
  without its site's name.
* **`test_export_service.py`:** the pinned hash of a whole exported bundle. I compared the old and new bytes: only two short cites, that same
  title and the id made from them differ.
* **`docs/data/cite-accuracy.md`:** a section on who a cite credits.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 15 test functions, 78 cases: 62 in the new `test_credited_authors.py` | 0. No old test covered replaced behavior; expected values were updated. | About 6, on one process |

More than 25 cases, because each limit in the rulings has its own page. A wrong author on a card is read aloud in a round.

* **Failing first:** on yesterday's code 31 failed, each on its own assertion. The cases that must leave a cite alone passed there, as they should.
* **Each limit switched off in turn:** 40 of 40 were caught by a failing assertion.

## Deviations from the spec

None from the spec. Five readings of the rulings, for the PM to check:

1. **"Position" also counts straight after the organization's own name or initials,** as "our position" does. The ruling's examples do not
   list it. Without it the one dev source would drop out, making the count 0 and not the proposal's 1.
2. **A role after a name is not a name on the line.** "By Mara Quell, Staff Writer" still wins. policy-002 needs this.
3. **The line also wins over a byline that today's reader found by its class, and over an organization typed as the author.** The first changes no
   measured source.
4. **One caption or one introductory line may stand between the title and the author line.**
5. **Any sign of a writer keeps the organization out:** a bio, an "about the author" heading, one signature at the end, or a byline we cannot read.

## Decisions and assumptions

* **A list of signers** is names under a heading such as "Signed", or three or more names in a row.
* **`cite.choose` stays at 1.1.0,** so prod and the prompt files do not change.

## Operator follow-ups

Both are for Charlie, on the Mac, in a new terminal window. Neither has been run. They do not depend on each other. Both make model calls, so both
refuse on a Wednesday or when a `DEBATE_` variable is set.

**Operator command, block A** (about 1 minute, $0.01 to $0.03, stopped at $0.10): records `cite.choose` 1.1.0 for the three changed cards.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t59-the-right-author-is-credited
ANSWERS="$HOME/.debate-intelligence/t20-cite-choose/cite.choose"
if [ "$(date +%A)" = "Wednesday" ]; then
  echo "STOP: it is Wednesday, the cloud run's day; run this on another day"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: a DEBATE_ variable is set in this shell; open a new window"
elif aws sso login --sso-session debate; then
  BEFORE=$(find "$ANSWERS" -type f | wc -l)
  uv run --frozen scripts/run_cite_eval.py --arm cite.choose-1.1.0-the-right-author --split all --choose 1.1.0 --model-mode fill --max-cost 0.10
  echo "exit=$?, new answers: $(( $(find "$ANSWERS" -type f | wc -l) - BEFORE ))"
fi
```

**It worked if** the last line is `exit=0, new answers: 3`, and the line above it shows author 0.956 or more, 30 cards and integrity 0. Send both lines
back. More than 3 new answers, or `exit=1` or `exit=2`: stop and send what it printed.

**Operator command, block B** (about 3 minutes, about $0.20, each cut stopped at $0.40): cuts the coach's two cards again from this checkout. It takes each
link from the original .docx, and uses that card's tag as what the new card must say. If a stored page is too old, `cut` fetches it again.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t59-the-right-author-is-credited
if [ "$(date +%A)" = "Wednesday" ]; then
  echo "STOP: it is Wednesday, the cloud run's day; run this on another day"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: a DEBATE_ variable is set in this shell; open a new window"
elif aws sso login --sso-session debate; then
  uv run --frozen python - <<'PY'
import json, os, subprocess, tempfile
from pathlib import Path
from debate_core.evidence.docx_manifest_part import read_embedded_manifest_bytes

cuts = Path.home() / "Documents/debate/cuts"
folder = Path(tempfile.mkdtemp(prefix="right-author-", dir=cuts))
env = {**os.environ, "DEBATE_ENV": "dev", "DEBATE_MODEL_MODE": "live", "DEBATE_MODELS__BUDGET_USD_PER_RUN": "0.40"}

def card(path):
    return json.loads(read_embedded_manifest_bytes(path))["cards"][0]

def spent():
    asked = subprocess.run(["uv", "run", "--frozen", "debate-research", "--json", "usage"], env={**os.environ, "DEBATE_ENV": "dev"}, capture_output=True, text=True, check=True)
    return json.loads(asked.stdout)["data"]["month"]["estimated_cost_usd"]

before, made, unverified = spent(), 0, 0
for name, pattern in (("the article's card", "PR10-*.docx"), ("the open letter's card", "TX10-*.docx")):
    old = card(next((cuts / "credentials-check").glob(pattern)))
    output = folder / f"{pattern[:4]}.docx"
    print(f"\n{name}: cutting, about a minute", flush=True)
    run = subprocess.run(["uv", "run", "--frozen", "debate-research", "cut", old["citation"]["canonical_url"]["value"], "--need", old["tag"], "--output", str(output)], env=env, capture_output=True, text=True)
    if not output.exists():
        print(f"  NOT CUT, exit {run.returncode}\n{run.stderr[-800:]}")
        continue
    new = card(output)
    made += 1
    unverified += new["verification_status"] == "UNVERIFIED"
    print("  author:", "; ".join(new["citation"]["authors"]["value"] or ["none"]))
    print("  title: ", new["citation"]["title"]["value"])
    print("  status:", new["verification_status"], f"(exit {run.returncode})")
print(f"\nSEND BACK ONLY THIS LINE: cut {made} of 2, UNVERIFIED {unverified} of 2, cost ${spent() - before:.2f}")
print(f"The two .docx files are in {folder}")
PY
fi
```

**It worked if** the last lines say `cut 2 of 2, UNVERIFIED 2 of 2`, the article's card names its two authors, and the open letter's card names the
organization and its title no longer ends in the site's name. **Send back only the line marked for it, and how many of the two authors are right.** The
authors and titles stay in the terminal.

**After both,** the session replays the golden set free, commits the scores and closes ac5.

## Follow-up work

* **Account names such as "admin":** the PM files this one (ruling 9).

## Checks

* **The affected set, run once:** 264 test files, 8,058 passed and 1 failed, 268 s; the slow tests, 12 passed, 22 s. The one failure was the pinned
  bundle hash above. After the update that file passes, 25 of 25. I did not run the whole set again.
* **Left to the pull request's CI:** 61 test files with 585 tests, `tests/smoke` and the CLI's `bucket_mode`.
* **ruff, and pyright over the whole project:** clean.
* **`validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev`:** OK.
* **The two blocks** were run against stand-ins for `aws` and `uv`, so nothing was called: each refuses when a `DEBATE_` variable is set
  or on a Wednesday, and block B reads the two .docx files and prints its lines.
* **Private words:** no title, author or publication of the coach's cards is in the branch's commits or this report.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
