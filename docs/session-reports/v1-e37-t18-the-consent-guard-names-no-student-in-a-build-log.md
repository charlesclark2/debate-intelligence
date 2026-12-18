# Session report: v1-e37-t18-the-consent-guard-names-no-student-in-a-build-log

| | |
|---|---|
| Task | `v1-e37-t18-the-consent-guard-names-no-student-in-a-build-log` — The consent guard's messages name no student, so a public build log carries none |
| Spec | [`plan_specs/v1/e37-calendar-and-announcements/t18-the-consent-guard-names-no-student-in-a-build-log.yaml`](../../plan_specs/v1/e37-calendar-and-announcements/t18-the-consent-guard-names-no-student-in-a-build-log.yaml) |
| Epic / release | `v1-e37-calendar-and-announcements` / `v1.6` |
| Branch | `task/v1-e37-t18-the-consent-guard-names-no-student-in-a-build-log` |
| Session status | COMPLETE |

## Summary

No build message, guard finding, start-of-season warning, donate-page check or export check now
prints text taken from content. The consent guard's two messages are the ones the spec named. The
no-entry message names the place where the run of capitalised words starts, as a line and column,
and the run's length. The stale-season message names the consent entry by its reference, and the
place. Every other message the site's build, guards and scripts print was swept, and each one that
could echo content now names a line and column, an entry's position, or a consent reference
instead (the full list is under ac2 below). A new module, `site/src/lib/source-position.ts`, finds
those places without reading a file. The coach's guide says what each message names and how to go
to a line and column. The PM should look first at "How a run of words is placed, and where it can
be wrong", and at the follow-up on file names.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-consent-guard-names-no-student-in-a` (Consent messages name no student) | Done | Tests first: `c06d1b7`, 51 failing. Then the messages: `2847a8b`. Then the sweep's later finds, each test first: export checks and axe output, the start-of-season warnings, a donations config key, the donate page's front matter, and the event ids. The guide: `4e264a9` |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: neither consent message prints the name it found, for an announcement, a page or a result; each names a reference or a location; tests shown failing first; an invented name never appears in any message | PASS | `site/tests/content-policy.test.ts`, describe "the consent messages name no student, for a page, an announcement and a result": the no-entry and stale-season message for a page (`line 6, column 20`), an announcement (`line 6, column 20`) and a result (`content/results.yaml, labels`, `line 18, column 26`). Plus a name the renderer changed (split over two lines, in bold, an apostrophe written `&#39;`) and a built page (`line 2, column 22 of the built page`). Each case checks that no word of the invented name is in the message, and the exact message. Red run at `c06d1b7`: `.venv/bin/python scripts/hard_stop.py 115 pnpm --dir site exec vitest run tests/messages-name-no-student.test.ts tests/content-policy.test.ts -t "<the new describes>"` → `Tests 51 failed \| 3 passed \| 124 skipped (178)`, every failure an AssertionError on a repeated name or a missing place (the 3 passing were source-position helper tests). Green now: see the node criterion. Planted breaks 1 and 2, below, put the name back in each message, and both are caught |
| ac2: every other message that interpolates content text is listed, with why it cannot hold a name or the change that makes it name a location | PASS | The sweep, below. Each message the sweep changed has a test in `site/tests/messages-name-no-student.test.ts` that plants an invented name (`Quinn Halvorsen`), an address (`quinn.halvorsen@example.com`) or a number (`414-555-0199`), and checks the message carries no word of it. Four more were found after the first red run, and each test was committed failing before its fix: the start-of-season warnings (`68ba906`), the donations config key (`201d273`), donate.md's YAML (`84b36a1`) and the event ids (`8b1167b`). The export checks' and the axe helper's failure output was changed first. The axe helper then got a test, and planted breaks 41 and 42 show that test catching the old output. The export checks have no test of their own failure output, since they read `site/out/`. 48 planted breaks, all caught |
| Node: `pnpm --dir site exec vitest run tests/content-policy.test.ts` | PASS | `.venv/bin/python scripts/hard_stop.py 115 pnpm --dir site exec vitest run tests/content-policy.test.ts` → `Tests 132 passed (132)`; `tests/messages-name-no-student.test.ts` → `Tests 54 passed (54)` |
| Prod build with the export checks | PASS | `SITE_ENV=prod SITE_URL=https://wfbdebate.com .venv/bin/python scripts/hard_stop.py 115 site/scripts/export-checks.sh` at `70c3ef0` → exit 0, `donate page check: passed`, `recorded 90 exported files`, `Test Files 14 passed (14)`, `Tests 152 passed (152)`. Over the real `site/content/`, the build printed no guard problem and no warning, so it printed no name (about 15 s) |
| Site lint and typecheck | PASS | `pnpm --dir site lint` → no problems; `pnpm --dir site typecheck` → no errors, at `70c3ef0` |
| Site tests | PASS, in parts | Every one of the 32 site test files passed during the session, in groups of 7 to 16 files. After the last source change, the 10 files it reaches passed: messages-name-no-student, content-policy, tournaments, results, shipped-content, layout-guard, schedule, icalendar, events and home → `Tests 733 passed (733)`. One command over all 32 files was refused by the session's permission check as a whole-suite run. CI's `site` job runs `site/scripts/pre-commit-checks.sh` on the pull request, which runs them all |
| Affected set (agreement 10) | Left to `ci` | `uv run scripts/affected_tests.py` → `site/ changed: the site's own pnpm checks test it; pytest does not.` 67 of 796 Python test files, reached through the guide and this report; no Python changed. `scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run` was stopped at its limit at 34% (load average 12.6 to 33 from other sessions), with no failure or error in the output. Inside the bound: `tests/docs` and `tests/scripts/test_check_promotion_source.py` (the one test that reads the guide) → `411 passed in 6.62s` |
| ruff, lint-imports, docs checks, specs | PASS | `uv run --frozen ruff check .` → `All checks passed!`; `uv run --frozen lint-imports` → `Contracts: 20 kept, 0 broken.`; `scripts/check_links.py` → OK; `scripts/check_command_blocks.py` → OK; `scripts/docs_index.py --check-descriptions` → OK; `uv run scripts/validate_specs.py` → OK. Pyright: no Python changed |

### How a run of words is placed, and where it can be wrong

The guard reads a page's visible text, rendered from its source: Markdown emphasis and links are
gone, entities are decoded, and a folded YAML value is unfolded. So the run it found is looked for
in the source file, word by word (`placeOfWords` in `site/src/lib/source-position.ts`). Between the
words the search allows any of these:

- whitespace, a line break included;
- Markdown emphasis (`*`, `_`, `~~`);
- an HTML tag;
- a non-breaking space written as an entity.

Inside a word, an apostrophe may be written any of the ways a source writes one: `'`, `’`, `''`,
`&#39;`, `&#x27;`, `&apos;`, `&rsquo;`, `&#8217;` or `’`. A word may not run on into more
lower-case letters. The search returns the **first** place in the file where the same words appear.

**Where it can be wrong.** If the same words also appear earlier in the file, in a part the page
does not show, the message points at that earlier place, not the one the guard read. Such a part
could be a YAML comment, a field the page does not print, or the front matter of an announcement
whose body has the run. The schedule's and the results' field pages hand the guard the whole file
as source, so for them "earlier" means anywhere above in the file, other entries included. Either
way they are the same words, so the coach's decision is the same: a person, or a phrase for
`permittedNamePhrases`. When the words cannot be found at all, the message says "somewhere in the
file", or "somewhere in the built page". No test or real build has produced that case; a renderer
change that spells something a new way would.

Other places are found the same way, first occurrence searched from where the previous finding in
the same file ended:

- an email address, a phone number, an image path, an announcement's HTML, a link or a picture
  (`placeOfText`: exact, then any run of whitespace matching any other, then ignoring case);
- a `[[TBD]]` marker;
- a misspelt key (`placeOfKey`: the first line that starts with the key and a colon);
- a YAML or JSON error (the parser's own mark or position, never its message).

An address or a phone number is reported once per distinct value, at its first place.

### The sweep (ac2)

Every message the site's build, guards and scripts can print was read: thrown errors, guard
findings, warnings, `console` output in `site/scripts/`, Zod issue messages, and the failure
output of the export checks. Each one that takes text from a content file, a config file or a built
page is below. A message that interpolates only code constants, schema facts, validated dates,
seasons, counts or positions is not listed one by one; the classes are at the end.

**Changed to name a place, a position or a reference** (each has a test in
`messages-name-no-student.test.ts` and a planted break):

| Message (file) | It printed | It prints now |
|---|---|---|
| A capitalised run with no consent entry (`publishing-policy.ts`) | the name | `names something at line L, column C (N characters of capitalised words) that has no entry ...` (ac1) |
| A name whose consent is for another season (`publishing-policy.ts`) | the name | `names the student of consent entry MC-... at line L, column C, whose consent entry is for season ...` (ac1) |
| An email address outside the allowlist (`publishing-policy.ts`, Students 6) | the address | `publishes an email address at line L, column C, which is not in the allowlist ...` |
| A phone number (`publishing-policy.ts`, Students 6) | the number | `publishes what looks like a phone number at line L, column C.` |
| An image with no entry, a lapsed entry, or a reference to come (`publishing-policy.ts`) | the image's path | `references an image at line L, column C, ...` with the entry's consent reference, or its position while the reference is to come |
| The published-form and first-name-only messages (`publishing-policy.ts`) | the consent reference, or the `[[TBD: note]]` while a reference was to come | the reference, or `student entry N ..., whose consent reference is still to come` |
| A script or iframe from another origin, an iframe (`publishing-policy.ts`) | the tag, with its `src` | `at line L, column C of the built page` |
| An announcement panel field still unset (`publishing-policy.ts`) | the announcement's heading | the field's label only |
| An unfilled placeholder, on every page and file (`content.ts` `placeholderPlaces`, `publishing-policy.ts`) | the note in `[[TBD: note]]` | `a [[TBD]] marker at line L, column C`. The note renders only as the TBD badge, so the name guard never reads it |
| A consent reference still to come (`media-consent.ts` `consentPlaceholders`) | the note | `a [[TBD]] marker in the consentReference of student entry N` (or image entry N) |
| The start-of-season warnings, printed in every build (`publishing-policy.ts`) | an image's path; the note of a reference to come | `consent MC-..., for image entry N,`; `consent for student entry N, whose reference is still to come,` |
| A single-word `permittedNamePhrases` entry (`media-consent.ts`) | the word, most likely a first name | `permittedNamePhrases.N: is a single word ...` |
| YAML that cannot be read: pages, announcements, `site.yaml`, `home.yaml`, `faq.yaml`, `events.yaml`, `tournaments.yaml`, `results.yaml`, `media-consent.yaml`, the news labels, `donate.md` (`content.ts` `unreadableYaml`, `announcements.ts`, `app/donate/donate-copy.ts`) | js-yaml's message, which quotes the offending line | `cannot be read: the YAML is not valid at line L, column C.` and what to look for |
| JSON that cannot be read: `email-updates.json` (`content.ts`), `site/config/donations.json` (`donations.ts`) | Node's message, which can quote the text (`Unexpected token 'Q', "..." is not valid JSON`) | `is not valid JSON at line L, column C` when Node gives a position, `is not valid JSON` when it does not |
| A field the file does not have, in every Zod-checked YAML and JSON file (`content.ts` `formatIssues`, `announcements.ts`, `results.ts`, `tournaments.ts`, `donations.ts`) | the key | `a field it does not have, at line N`, or `has a field it does not have` for the donations config |
| A token other than `{provider}` (`content.ts`, email updates) | the token | its line and column |
| An academic-case claim's source still `[[TBD]]` (`content.ts`) | the claim's title | `..., in academic-case claim N` |
| An entry-point card (`content.ts`) | the card's title and address | `entry-point card N ...`, with the destination page's file path |
| `primaryNavigation` and `alwaysInFooter` (`content.ts`) | the slug | `primaryNavigation entry N ...` |
| A page's front-matter field with an em dash (`content.ts`) | (field names only, kept) | `the atAGlance item N's label ...` names the item by position |
| An announcement's script, embed, raw HTML, unsafe link, image from another site (`announcements.ts`) | the tag, the `href` or the `src` | `contains a script at line L, column C`, `links, at line L, column C, to ...` |
| An announcement's picture that is not a file in `site/public/` (`announcements.ts`) | the path | `shows an image at line L, column C, which is not a file in site/public/` |
| An announcement file whose name carries a consented student's name (`announcements.ts`) | the file name | `content/announcements, file N in alphabetical order`, checked before any other check that prints a file name |
| A result's entry (`results.ts`) | the off-schedule tournament's name; an unknown `scheduleId` | `result N (schedule-id)` only for an id on the schedule that carries no consented name; `result N (off the schedule, DATE)`; otherwise `result N` |
| A result's placing (`results.ts` `placingProblem`) | the placing, free text | `describes a loss`, `is a record, not a placing`, `is not a placing this site publishes` |
| A result's unknown `scheduleId` or event; a tournament's unknown event (`results.ts`, `tournaments.ts`) | the value, and the list of `content/events.yaml` ids (free text, an `anchorId`) | the field, and `Use an event's id exactly as that file writes it` |
| A tournament's entry (`tournaments.ts`) | the `id` as written | `tournament "id" (entry N)` only for an id of the right shape that carries no consented name; otherwise `tournament entry N` |
| A donate-page finding (`scripts/check-donate-page.ts`) | the element with its `href`, `src`, `action`, `autocomplete`, `name` | `the <tag> element number N on the page` |
| A check instruction the page does not show (`scripts/check-donate-page.ts`) and the config's payee or recipient (`donations.ts`) | the value | the field's name |
| The export checks (`site/tests/export/`) | on failure, vitest prints the value it was given: whole pages (`/news/`, the home page, every page in `login-flag`), the address found, off-origin URLs, form fields' HTML, FAQ sentences | yes-or-no assertions through `expectBuilt` (`built-export.ts`), elements as `the <tag> element number N`, an address by its place, a FAQ sentence by its position |
| Accessibility results (`site/tests/axe.ts`, used by 13 unit test files and the export a11y check) | on failure, `toEqual([])` printed axe's result whole, with each element's HTML and text | the rule, its impact and help, and each element's selector |

**Kept, because it cannot hold a student's name, or is not content:**

| Message | Why it is kept |
|---|---|
| A file's path as a finding's location (`content/pages/*.md`, `content/announcements/*.md`, `build-export.mjs`'s list of changed sources) | It is the place every other message points into, and a coach needs it. An announcement file name with a consented student's name is refused first, by position. Neither name is checked for an unconsented name: see Follow-up work |
| Two announcement files that come to one address, and a file in the folder that is not `.md` (`announcements.ts`) | Both print file names, after the consented-name check has passed for them. Same limit as above |
| An acronym not spelled out (`content.ts`, `announcements.ts`, `donate-copy.ts`) | The acronym comes from `ACRONYM_EXPANSIONS`, a fixed list in code |
| Excluded-evidence wording (`content.ts`) | The words are the match of one of three fixed patterns (graduation rates, dropouts, "at risk") |
| An em dash (every loader) | Names a line number or a field name, never the text |
| The published form's `" (2028)"` (`publishing-policy.ts`) | The graduation year only, the published suffix |
| Dates and seasons (`is before date (D)`, `D is outside the S season`, `must be a season before ...`, `S is recorded twice`, `is after the tournament starts (D)`) | Printed only after the schema accepted them as dates or seasons; Zod 4 runs these refinements only on input that passed |
| A tournament's `status` (`only a conditional tournament has a condition; this one is S`) | A value of the `TOURNAMENT_STATUSES` enum |
| Zod's own messages (`invalid_type`, `invalid_value`, `too_small`, `invalid_format`, custom messages) | They state what the schema expects, never the input. The one kind that echoed input, `unrecognized_keys`, is changed above. Issue paths are schema keys and array positions: no schema uses `z.record` |
| The donations config's `approvedUrl`, `approvedHost` and `policyVersion` (`donations.ts`, `check-donate-page.ts`) | Config, not content: the district's payment address and the policy version, which must match `docs/policies/donations.md` word for word. Today the district has none |
| `SITE_BUILD_DATE`'s value (`announcements.ts`) | An environment variable, not content |
| `visual-qa.mjs`'s failures and report | Page paths, scores, axe rule ids and selectors; no element HTML. A local tool, not run in CI |
| `export-fingerprint.mjs` | Source and export file names and git's own stderr |
| The guard's findings in `tests/export/schedule.export-test.ts`'s `toEqual([])` and the other `toEqual([])` over findings | The findings are the messages above, which carry no content text now |
| `results.ts` speaker and partner messages, `tournaments.ts` `online-at-school` and `held` messages | Counts, code constants (`SCHOOL_NAME`, the enums) and field names |

### Planted breaks

`/private/tmp/claude-501/s/986984796358/scratchpad/plants/plant.py` (a scratch harness, not
committed) puts the content back into one message at a time. It runs
`pnpm --dir site exec vitest run tests/messages-name-no-student.test.ts tests/content-policy.test.ts tests/donate-page-guard.test.ts`,
records the result, and restores the file with `git checkout --`. All 48 are caught:

| # | Planted | Caught by |
|---|---|---|
| 1 | the name back in the no-entry message | 12 tests, content-policy's ac1 cases among them |
| 2 | the name back in the stale-season message | 9 tests |
| 3–4 | the address; the number | content-policy's email and description tests; messages-name's phone test |
| 5–7 | the image path, in each of the three image messages | 3 to 9 tests each |
| 8–9 | the matched tag after the cross-origin and iframe messages | the built-page test |
| 10 | the announcement's heading and note in the unset-field message | 2 tests |
| 11–12 | the placeholder note; the reference's note and the student's name in consentPlaceholders | 4 and 3 tests |
| 13–21 | each announcement message: script, embed, raw HTML, link, image from another site, missing picture, unknown field, YAML excerpt, file name | one test each |
| 22–25 | result: unknown `scheduleId` printed, placing, event, unknown field | one or two tests each |
| 26–29 | tournament: id with a consented name, id of another shape, unknown field, event | one or two tests each |
| 30–35 | content: YAML excerpt, JSON excerpt, unknown key, token, claim title, navigation slug | one to five tests each |
| 36 | the single-word phrase | 2 tests |
| 37–40 | donate element's HTML; instruction value; donations JSON excerpt; JSON with a position | one or two tests each. #40 was first **missed**: no test reached the line-and-column branch. `7875a99` added one for each JSON reader, and the rerun caught it |
| 41–42 | axe: element HTML for the selector; the raw result | the accessibility-results test |
| 43–44 | the image path and the reference's note back in the warnings | the warnings test |
| 45 | Zod's message for an unknown donations key | the donations key test |
| 46 | the YAML excerpt from donate.md | the donate front-matter test |
| 47–48 | the `content/events.yaml` id list, back in the result and tournament messages | the event-id tests |

Logs: `/private/tmp/claude-501/s/986984796358/scratchpad/plants/run-*.txt`.

## Files changed

- `site/src/lib/source-position.ts` (new): lines and columns, runs of words, parse-error places
  and key lines, from a file's text.
- `site/src/lib/publishing-policy.ts`, `content.ts`, `announcements.ts`, `results.ts`,
  `tournaments.ts`, `media-consent.ts`, `donations.ts`, `site/src/app/donate/donate-copy.ts`,
  `site/scripts/check-donate-page.ts`: the messages in the sweep. `ContentPage` and
  `Announcement` carry `source`, the file's text, so the guard can place what it finds. YAML and
  JSON reading goes through `parseFrontMatter`, `parseYamlFile` and `parseJsonFile` in
  `content.ts`. `donations.ts` keeps its own small JSON-place function, because Node runs it
  directly after the build, so it imports no other site file.
- `site/tests/messages-name-no-student.test.ts` (new) and the ac1 describe in
  `content-policy.test.ts`: the tests above.
- The other site tests: they pinned the old wording, names and paths. They now pin the place, and
  where they planted something, they check it is not printed. Each still refuses what it refused.
- `site/tests/axe.ts`, `site/tests/export/*`: failure output prints no page text.
- `docs/guides/coach-website-editing.md`: these sections now say what each message names, and a
  new "Finding the spot a message names" says how to go to a line and column:
  - the backstop paragraph;
  - "Add a tournament" step 4;
  - "Check a change";
  - "What the build refuses" under Results, Announcements and the donate page;
  - the "names something" advice;
  - the "When something goes wrong" table.

## Deviations from the spec

- **The sweep went past messages to test failure output.** The PM's context asked about "the
  export checks that echoes page text". A failing vitest assertion prints the value it was given,
  so the export checks, and the axe helper the unit tests share, were changed to print no page
  text. All are in `site/tests`, inside the spec's packages.
- **The donate page's front matter (`site/src/app/donate/donate-copy.ts`)** called gray-matter
  directly, so a YAML error printed the line. It now reads through the loader. It is under
  `site/src`, inside the packages.
- **A `[[TBD: note]]`'s note is no longer printed anywhere.** The spec named only the consent
  messages. Notes render only as the TBD badge, so the name guard never reads them; printing them
  put unguarded text in the log.
- **Event ids are no longer listed** in the unknown-event messages: they are free text in
  `content/events.yaml`.
- **An address, a phone number or an image is reported once per distinct value**, at its first
  place, so two findings no longer point at the same spot. The rules refuse exactly what they did
  before.

No rule was loosened. Every test that refused something before still refuses it. Only the words of
the message changed.

## Decisions and assumptions

- **Line and column, as an editor counts them**, both from 1. The guide shows VS Code's Go to
  Line/Column (`47:12`).
- **The length is in characters of the run as the page shows it** (`name.length`), so it can differ
  from the source's when the source writes an entity or emphasis inside the name.
- **"of the built page"** marks a place in exported HTML, which only the export checks read. The
  guide says to find the same words in the content file.
- **A known identifier stays printed when it is safe**: a tournament id of the right shape, or a
  result's `scheduleId` that is on the schedule. Neither may carry a consented student's name
  (`identifierNamesStudent`). An id that is malformed or unknown is never printed.

## Operator follow-ups

None.

## Follow-up work

- **File names are printed as locations and are checked only for a consented student's name**
  (`identifierNamesStudent`). An unconsented name in a page's or an announcement's file name
  would print in every message about that file. It would also publish as the page's address. The
  build cannot tell a name from other words in lower case. For E37's PM: a rule to propose for the publishing policy, or a check that
  refuses any file name the coach has not reviewed.
- **Next.js's own build errors** (a render error in a page, for example) print what Next prints.
  They were not swept, being outside the site's own code. They do not happen on content that loads.
- **Unit tests over the shipped content**, outside the axe helper, still use `toEqual` and
  `toContain` on values derived from it, for example in `shipped-content.test.ts` and
  `pages-a11y.test.tsx`. A failure there could print shipped text. The same `expectBuilt` approach
  would close it. Proposed as a small follow-up in E37.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a full merge. ac1, ac2 and the node pass, and the Goal is `Succeeded`.

* **ac1 is built as asked.**
  * The no-entry message names a line, a column and a length, never the text.
  * The stale-season message names the consent reference and the place.
  * Both are shown for a page, an announcement and a result, and for a name the renderer changed.
  * Each test checks that no word of the invented name appears.
  * Red: 51 failed at assertions.
* **ac2 went further than the spec, rightly.** A public log can carry text from any message, and from
  a failing assertion, not just the two named.
  * The email-address and phone-number messages now name a place. A student's contact details in a
    public log were as serious as a name.
  * The same goes for the image paths, the `[[TBD]]` notes, the YAML and JSON parser excerpts, and
    Zod's unrecognized keys.
  * Event ids, the donate guard's element dumps, the export checks' failure output and the axe
    helper's results are covered too.
  * The kept list gives a reason for each item.
  * Four late finds were each committed failing before their fix.
* **48 planted breaks, all caught.** #40 was missed at first and closed with a test, not explained
  away.
* **"How a run of words is placed" is honest about its limit.** The first occurrence may sit in a
  part the page does not show, but it is the same words, so the coach's decision is the same.
  Accepted.
* **The deviations are accepted.** Each is a tightening inside `site/src` or `site/tests`, and no
  rule was loosened.
* **The diff stays inside the packages.** It does not touch `site/content`, and no real student's
  name appears in it (the PM checked).
* **The checks.**
  * The prod build with the export checks is clean over the real content.
  * Lint and typecheck are clean.
  * Every site test file passed, in groups. The pull request's `ci` site job runs them all at
    once. **Merge only on a green `ci`.**
* **Follow-ups, to the PM's V1.x list (p3, not filed now):**
  * a file-name rule for the publishing policy, or a check that refuses an unreviewed file name;
  * `expectBuilt` for the unit tests over shipped content.

  Next.js's own render errors need nothing.

`scripts/task pr`
