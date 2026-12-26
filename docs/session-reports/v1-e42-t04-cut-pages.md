# Session report: v1-e42-t04-cut-pages

| | |
|---|---|
| Task | `v1-e42-t04-cut-pages` — The Cut a card page: paste a sentence or link, watch the job, copy or download the card |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t04-cut-pages.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t04-cut-pages.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t04-cut-pages` |
| Session status | PARTIAL: everything is built and tested; ac5 is the operator's, so the Goal stays InProgress |

## Summary

A student who has the coach's grant can now open **Cut a card** on the tub: type a sentence, link an article or let the site
search, pick a topic, watch the cut, and then read, copy, download or delete the card. Today the form has no type picker and names
Amazon, because no typed `card.select` is pinned and the pinned route is Bedrock. Both follow the committed prompts and routing file,
which the tub's image now ships, and the typed form and the Anthropic wording are built and tested too.

The tub's role gains its two deletes in Terraform. `tub cutting on` now refuses without `--worker-checked`. No text claims any more
that the coach's credentials cannot read a cut. Nothing was deployed, applied or turned on, and no model was called.

The PM's three rulings of 2026-12-26 are built: a student's copy and download are each recorded before the card is given, the card's page
names each part of the cite that is not confirmed, and step 5 no longer waits for an answer on format 5.

**Look at first:** [what the rulings changed](#the-pms-rulings-2026-12-26), with one correction to what I asked in question 2. Then
[the student's sentences](#every-sentence-the-student-reads), for the coach, and [the operator's steps](#operator-follow-ups).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `cut-pages` | Done, but for ac5 | `uv run pytest packages/debate_api/tests -k cut_page` → 36 passed. ac5 stays with the operator, so the Goal stays InProgress |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, the page takes a sentence or a link and a type, shows progress and failure, and gives the card with Copy card and download | PASS | `test_cut_page.py`, and `browser/test_cut_page_in_chromium.py` at two Chromebook sizes and a phone's. Red first: with no pages, 34 tests failed and 4 errored |
| ac2, no provenance line in a copy or a download, and no page without the grant | PASS | The copy holds the tag, the cite and the text and nothing else, and the file is the worker's, byte for byte. The cite's marks are [ruling 2](#the-pms-rulings-2026-12-26). Without the grant every `/cut` path answers as a page that does not exist. Letting everyone in made 8 tests fail |
| ac3, the AI is named, the article is shown, no picker without a typed prompt, and a student can delete a job | PASS | `test_cut_page.py`, `test_cut_job_service.py`, `test_cut_job_choices.py` |
| ac4, the role gains the two deletes and nothing else; no student deletes another's job | PASS | `scripts/terraform_checks.sh` → `All Terraform checks passed.` in 51 s. Red first: 4 of 29 module runs failed, on 5 assertions. Serving any owner's job made 8 tests fail |
| ac5, dev's plan, its apply, and a deleted job gone from the table and the bucket | **NOT RUN** | It needs the operator's AWS credentials, after the merge. [The steps](#operator-follow-ups) |
| ac6, `tub cutting on` refuses without the flag; no text says the coach's credentials cannot read a cut | PASS | `test_tub_cutting.py`. Red first: 4 of 15 failed. The text test reads the six files that say what those credentials see |
| ac7, the image holds the committed `prompts/`, and the deploy refuses without it | PASS | `test_tub_deploy.py`. Red first: 6 of 30 failed. The form is opened from the files the image was built with |
| ac8, missing text is named by kind and count, or the card is said to be unchecked; the copy and the file stay as they are | PASS | `test_cut_page_words.py`, `test_cut_page.py`. Red first: 22 of 23 page-words tests failed |
| ac9, where types are offered a cut must name one, with nothing counted or charged | PASS | `test_cut_job_service.py`, `test_cut_page.py`. Allowing no type made 3 tests fail |
| ac10, the form names the company and how long it keeps the text; how to report a card; the declined message; what a delete leaves | PASS | `test_cut_page_words.py`, `test_cut_choice_files.py`, `test_cut_page.py`, for both routes |

**Other checks,** all on the branch's last code commit:

| Command | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, under `hard_stop.py 600`, once after the rulings | 12,658 passed in 407 s, and the slow tests, 45 passed in 34 s. After it only the import lines of two test files changed, for `pyright`; those files: 46 passed |
| The same, before the rulings | 5 failed, 12,465 passed. All five were the landscape pages' size allowance, fixed then, and they pass now |
| `uv run pytest packages/debate_api/tests -k cut_page` | 36 passed in 4.5 s |
| `ruff check .` and `ruff format --check .` | All checks passed; 2,677 files already formatted |
| `pyright`, the whole project | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/check_thin_handlers.py` | OK, 91 handlers within 25 statements |
| `scripts/terraform_checks.sh` | All Terraform checks passed, before the rulings, which change nothing in `infrastructure/` |
| `scripts/check_links.py`, `scripts/check_command_blocks.py`, `scripts/docs_index.py --check-descriptions` | OK |
| `uv run scripts/validate_specs.py` | OK: 820 files, 755 tasks |

**Left to the pull request's CI,** which must be green before the merge: 61 files, 585 tests, in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. This task changed none of those files. The tub's image was not built here: `tub_deploy.sh`'s tests stub Docker, and the first real build is the operator's step 5.

**Planted breaks.** Twelve before the rulings, one at a time, each undone afterwards: another owner's job served; an unverified result shown; its file
served; the record deleted before the files; a running job deleted; a missing type accepted; the cuts left counted without the
dollars; an unchecked card not said to be; Anthropic's copy not mentioned; everyone let in; the company taken from one of the two article
prompts; the warning left off the page. All 12 were caught.
Ten more for the rulings: a card given though its record failed; a copy not recorded; a download recorded as a copy; a download recorded before
its file is read; a refused card recorded; an unknown cost recorded as 0; the copy's route not catching a failed record; a missing author not named; credentials a model
wrote not named; the page's line left off. All 10 were caught.

## Every sentence the student reads

The coach read every one on 2026-12-26. All stand as written but two, which are changed here as the coach worded them
([deviation 4](#deviations-from-the-spec)). The sentences marked *Amazon* or *Anthropic* follow the pinned route; the rest are the same for
both. No sentence has a dollar figure.

### The form

* *Heading:* Cut a card
* Give one sentence you want a card to prove. The site finds an article, or uses the one you link. An AI model chooses the passage and writes the tag. The card's words are then checked against the article.
* Check the card and its cite yourself before you use them.
* You have 2 cuts left today. *(or* 1 cut*)*
* **Your sentence.** Up to 300 characters. Don't type anyone's name, and don't paste another team's card.
* **Link to an article (optional).** Leave this empty to have the site search for an article.
* **Topic.** Choose a topic
* **What the card should prove** *(only where a typed version is pinned, so not today)*
  * **Uniqueness.** Shows how things are now, before anything changes.
  * **Link.** Shows that the plan or position causes the change you are arguing about.
  * **Internal link.** Shows how that change leads to the final harm or benefit.
  * **Impact.** Shows what the final harm or benefit is, and why it matters.
  * **Answers.** Shows why something the other side argues is wrong.
  * **Kritik.** Shows what is wrong with the thinking behind the other side's position. *(not offered until a pinned version guides it)*
  * These types can't be cut here yet: kritik.
* *Amazon:* Your sentence and the article are sent to Amazon, which runs the AI and keeps nothing.
* *Anthropic:* Your sentence and the article are sent to Anthropic, which runs the AI. Anthropic keeps them for up to 30 days, or longer if its safety checks flag them.
* *Button:* Cut a card
* If a card looks wrong, show it to your coach on your own screen. This site shows your cuts only to you.
* *Heading:* Your recent cuts
* Each one is kept for 7 days. *(or* You have no cuts from the last 7 days.*)*
* *Under each one:* Running, Card ready *or* No card was cut. Asked for Dec 22, 9:05 AM.
* *After a delete:* Your cut is deleted.

### In place of the form, or when it is refused

* You have a cut running. Wait for it to finish before you start another. See how it is going
* You already have a cut running. Wait for it to finish.
* Your coach has turned off card cutting for now.
* You've used today's cuts. You can cut again tomorrow.
* The team has used its cuts for today. Ask your coach if you need a card cut.
* The team has used its cuts for this month. Ask your coach if you need a card cut.
* Other cuts are running. Try again in a few minutes.
* You've asked for 6 cuts this hour. Try again at 4:00 PM.
* Write one sentence, on one line, of 15 to 300 characters.
* Choose a topic.
* Choose a card type.
* That type of card can't be cut here yet. Reload the page and try again.
* That link can't be used here. Give the address of a public article.
* Cards can't be cut from that site. Give a link to a public article.
* Reload the page and try again.
* The cut could not be started. Try again in a minute.
* Card cutting can't be reached right now. Try again in a minute.

### While it runs

* *Heading:* Your cut is running
* Waiting to start. / Starting. / Reading your sentence. / Searching for articles. / Reading an article. / Choosing the passage and marking it up. / Checking the card's words against the article.
* This can take several minutes. You can close this page. Your cut carries on, and you'll find it under Cut a card.
* The cut could not be looked up right now. Try again in a minute.
* The site did not answer. Your cut carries on. Trying again…

### The card's page

* An AI model chose this passage and wrote the tag. The card's words were checked against the article. Check the cite yourself before you use this card. Its author and date were read from the article's page and may be wrong.
* *Under the cite, only when a part of it is not confirmed:* Check the author's credentials. This site could not confirm them.
  * *The other parts it can name:* the author, the title, the publication, the date, the link, the accessed date. *With one of these:* Check the author. This site could not confirm it. *With two or more:* Check the author and the date. This site could not confirm them.
* *Heading:* The article it came from. *Then* Title, Publication, Author, Date, Fetched on *and* Link. *For one that is absent:* Not found on the article's page
* *The warning, only when there is something to say, above the two buttons:*
  * This card is missing 1 section heading and 2 pieces of lists from the article.
  * *The other kinds:* box of text, set-off quotation, table, social media post, paragraph, group of words inside a paragraph
  * The article's page has 2 more pieces of text inside this passage. They may or may not be part of the article.
  * This card could not be checked for missing text, because the article is not a web page. *(or* our copy of the article's page is missing, *or* could not be read, *or* does not match its text*)*
  * This card was not checked for missing text.
  * Compare the card with the article before you use it. Open the article
* *Button:* Copy card. Keeps its formatting.
* Copying the card… / Copied. Paste it into Google Docs or Word. / The card was not copied. Try again. / This browser cannot copy a formatted card. Select the card's text and copy that.
* *Link:* Download .docx
* *Heading:* What you asked for. *Then the sentence, and* From the link you gave: …
* If something here looks wrong, show this page to your coach on your own screen. This site shows it only to you.
* Your card can't be opened right now. Try again in a minute. *(also what Copy card and the download say when the record of it cannot be written)*

### When no card was cut

* *Heading:* No card was cut
* The cut could not be started. Try again in a minute.
* Your coach has turned off card cutting for now.
* The cut waited too long to start. Try again.
* The cut stopped before it finished. Try again.
* Something went wrong on our side. Try again, and tell your coach if it repeats.
* That topic is not one we can search. Pick another.
* That type of card can't be cut here yet. Reload the page and try again.
* The article search did not answer. Try again in a few minutes.
* No article was found for that sentence. Try saying it another way.
* That link cannot be used here. Give the address of a public article.
* The article could not be read. It may be behind a paywall, or its site may refuse us. Try another.
* The model that cuts cards did not answer. Try again in a few minutes.
* The AI declined this request. Try another article or sentence, or ask your coach.
* No passage held up when it was checked against its article. Try another.
* This cut reached its spending limit before a card was finished.
* The cut took too long, so it was stopped. Try again.
* The card is no longer available. Cut it again.

### The delete button

* *Heading and button:* Delete this cut
* *Amazon:* This erases your sentence, the card and its file from this site. It can't be undone. It doesn't give you a cut back.
* *Anthropic:* the same, and then: It does not delete the copy Anthropic may hold, which Anthropic keeps for up to 30 days, or longer if its safety checks flagged it.
* *The question it asks:* Delete this cut? It can't be undone.
* This cut is still running. You can delete it once it finishes.
* The cut could not be deleted right now. Try again in a minute.

A delete follows the route the cut was made on, not today's. A cut from before the route was recorded says nothing about Anthropic.

## The pages at a Chromebook's width

Seen in Chromium at 1366×768 and 1280×800, with a made-up student, sentence, article and card. Nothing scrolls sideways, and the
header, with its new *Cut a card* link, stays on one line, 51 pixels high. Each page is one column, 56rem at most.

* **The form, Amazon and no picker:** the two opening paragraphs, *You have 2 cuts left today* in bold, the sentence box, the link, the topic
  list, the line about Amazon, and a blue *Cut a card* button. The button's lower edge is 691 pixels down, so all of the form shows on a
  1366×768 screen, less what Chrome's own bars take. *Your recent cuts* is below it.
* **The form, Anthropic and typed:** the same, with a framed list of radio buttons under the topic, none chosen, each with its plain line, and
  the types not offered named under them. The button is about 980 pixels down, so the student scrolls to it.
* **Running:** the heading, one line in a grey box that changes as the cut goes on, and what was asked for.
* **The card:** the AI paragraph, the tag, the cite, a cream line naming any part of the cite to check, the article's facts, a cream warning box when text is missing, Copy card and the download
  in a grey box, then the card. Text that is read is large, underlined and highlighted in the team's blue; the rest is small.
* **No card:** the heading *No card was cut*, and the reason in a red box.

## Files changed

* **`debate_core.application.cut_jobs`** (and its port, store, fake and contract): the cuts left, the recent jobs, the student's delete, the
  refusal of a cut with no type, the company that was sent the text, the card as the page shows it, and the page's words.
* **`debate_core.integrations.cut_jobs`:** reads the Word file, and the form's choices from the committed files.
* **`debate_api`:** the two pages, the copy, the download and the delete, the pages' own script and styles, and the image's `/opt/tub`.
* **`infrastructure/modules/evidence_search`:** the two deletes, and the corrected description.
* **`debate_cli`:** `tub cutting on --worker-checked`.
* **The audit record,** by the PM's ruling: `docs/data/tub-audit-record.schema.json`, `debate_core.application.tub.audit` and the schema's test gain
  `cut-copied` and `cut-downloaded`, and nothing else.
* **`scripts/tub_deploy.sh`:** ships the files the form follows, and refuses without them.
* **`docs`:** [the cut worker's runbook](../runbooks/cut-worker.md) (the student's delete, a trial cut in dev, and a commit check that asks for
  `v1-e09-t43` too), the tub's runbook, the accounts guide, and dated notes in ADR-0021.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 85 (148 cases in the ordinary run, 3 in the browser). Eight of them are for the rulings, and the audit schema's tests cover both new names | 4: two status tests whose card moved to the page, the reminder after `tub cutting on`, and a card type test that a stricter one replaces | 6.1 s in one process, and 42 s for the three browser cases, in the slow tier |

More than 25, because this is the first page where a student gets a card. Ownership, VERIFIED only, the delete and the caps are access
control, evidence and spending, which keep their thorough tests.

## Deviations from the spec

1. **One file outside the spec's packages:** `docs/data/tub-audit-record.schema.json`, which the PM allowed on 2026-12-26 for the two records.
2. **The Word file is given as the worker writes it.** The marks in a cite are `v1-e42-t11`'s ([ruling 2](#the-pms-rulings-2026-12-26)).
3. **The tub's image also holds three config files.** The spec names `prompts/` alone. The form also needs the topics
   (`config/argument_taxonomy.yaml`), the worker's settings (`config/cut_worker.toml`) and the routing file they name, to list the topics and to name
   the company by the route.
4. **The pages do not say "upsetting".** The spec asks how to tell the coach about "a bad or upsetting card". The coach took "or upsets you" out of both sentences on
   2026-12-26: "If a card looks wrong, show it to your coach on your own screen", and the same on the card's page. The PM ruled that the coach's
   wording meets the spec.

## Decisions and assumptions

* **The cuts left start at 2, not at the cap.** The spec counts what the dollars still cover at $0.75 a cut, and a student's day is $1.50. So a fresh day
  shows 2 in dev (cap 3) and in prod (cap 5), and after a cheap cut it can still show 1. It never promises a cut that would be refused.
* **The cut pages have their own script and stylesheet,** `cut.js` and `cut.css`. A landscape page may weigh 28 KiB besides its body (`v1-e32-t57`), and 1,117 bytes
  of that were left. In the shared files the new code broke five landscape tests, so no other page loads it now.
* **A running cut cannot be deleted** until it ends, 27 minutes at the latest, because its worker would write the card after the delete.
* **The files go before the record,** so a delete that fails half way can be tried again.
* **A bad card is reported by showing it.** The student shows the coach their own screen, because the site shows a cut only to the student. The page does not say that
  the coach cannot see one, because the coach's AWS credentials could.
* **`--worker-checked` is the flag's name,** and its refusal is a usage error, exit 2, before anything reaches AWS.

## Things to know before cutting goes on

* **The tub and the worker are deployed together when a prompt or the route changes,** with cutting off in between. The form follows the tub's own image, so one
  deployed without the other could offer a type the worker does not cut, or name the wrong company. Both runbooks say so.
* **Deploy the tub before the worker that reports a declined request** (`v1-e42-t14`). An older tub cannot read a failure it does not know.
* **The form names the AI company alone.** The article search also sends its providers short queries made from the sentence, or the sentence itself when that step
  fails, as ADR-0021 (5) and the policy allow.
* **The delete text does not mention the audit records,** which hold no sentence and stay 400 days.
* **Prod's one later apply carries this task's two deletes** with `v1-e42-t09`'s changes, because both environments share the module. The plan's lines are the same.

## The PM's rulings, 2026-12-26

**1. A copy and a download are recorded (A).** `CutJobService.copy` and `document` open the card or the file, write `cut-copied` or
`cut-downloaded`, and only then give it.

* Each record holds the time, the account's subject, its role, the job's id, sentence or link, the outcome and the cost, or that the cost is unknown.
* When the record cannot be written nothing is given: `503`, with *Your card can't be opened right now. Try again in a minute.* The log line has the
  form the runbook's row already names, and the row now names both records.
* A stranger's try, a card that is not VERIFIED and a file that cannot be read leave no record.
* Red first, against a skeleton that gave the card and wrote no record: 13 tests failed. They cover both records, a failed write for each, and that no word of the card, the
  sentence, the link or the title is in either.

**2. The page names each part of the cite that is not confirmed (A).** It needed nothing from the worker: the result it reads holds the whole
cite, with whether each field is confirmed. The rule is the one the Word file's marks follow, and a test holds the two together. The copy does not carry it. Red first:
9 tests failed.

*A correction to my question.* I wrote that a VERIFIED card's file can say `[author unverified]`. It cannot. The verifier refuses VERIFIED to a card whose author, title,
publication, date or link is not confirmed. That leaves credentials and the accessed date. The web worker confirms the accessed date itself, and it does not run
`cite.choose`, the step that writes credentials nobody confirmed. **So today no web card's file has a mark, and its page has no such line.** Both start with `v1-e42-t10`,
when a model writes the credentials.

**3. No format 5 move first (A).** Dev's tub has run `7d419977` since 2026-12-25, and that commit holds `v1-e39-t35`. Step 5 still prints what it runs, and
stops if that is a build without it.

No question is open.

## Operator follow-ups

These are ac5, in order, after the merge. **None runs on a Wednesday.** Cutting stays off, and nobody is put in the `card-cutting` group.
The blocks are [the runbook's](../runbooks/cut-worker.md#the-students-delete-v1-e42-t04). `WT` is the checkout of `dev` that applies dev, with its
`owner.auto.tfvars`.

**1. Dev's plan** (~1 min; changes nothing). **It stops for the PM.**
Where: a new terminal
```bash
WT=/path/to/your/dev/checkout
cd "$WT"
git pull --ff-only
aws sso login --sso-session debate
student_delete_plan() (
  set -o pipefail
  umask 077
  root="infrastructure/envs/dev"
  saved="${root}/student-delete.tfplan"
  text="/tmp/student-delete-dev-plan.txt"
  keep_it=no
  ended() { trap '' INT TERM HUP; [ "$keep_it" = yes ] || rm -f "$saved"; }
  trap ended EXIT
  trap 'echo "STOP: interrupted. Nothing has changed, and no saved plan is kept." >&2; exit 130' INT TERM HUP
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; plan tomorrow"; exit 1; fi
  if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; exit 1; fi
  if ! grep -q '"DeleteACutJob"' infrastructure/modules/evidence_search/main.tf; then echo "STOP: this checkout does not hold v1-e42-t04"; exit 1; fi
  if [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' "${root}/owner.auto.tfvars")" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the tub's two lines"; exit 1; fi
  if [ "$(grep -cE '^tub_cut_image_digest += "sha256:[0-9a-f]{64}"$' "${root}/owner.auto.tfvars")" != 1 ]; then echo "STOP: owner.auto.tfvars does not hold the cut worker's digest line once"; exit 1; fi
  rm -f "$saved" "$text"
  AWS_PROFILE=debate-admin terraform "-chdir=${root}" init -input=false > /dev/null || { echo "STOP: terraform init failed"; exit 1; }
  AWS_PROFILE=debate-admin terraform "-chdir=${root}" plan -input=false -no-color -out=student-delete.tfplan > "$text" || { echo "STOP: the plan failed"; exit 1; }
  grep -E '^(Plan:|No changes)' "$text"
  held=$(AWS_PROFILE=debate-admin terraform "-chdir=${root}" show -json student-delete.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | "\($c.actions | join("+")) \(.address): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))"' | LC_ALL=C sort) || { echo "STOP: the saved plan could not be read"; exit 1; }
  echo "$held"
  expected='update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description'
  if [ "$held" != "$expected" ]; then echo "STOP: this is not the plan expected, and it is not kept. Send the PM these lines and ${text}"; exit 1; fi
  keep_it=yes
  echo "OK: the two changes expected and no other. Send the PM these lines and ${text}"
)
student_delete_plan
```
Success looks like exactly this:

```text
Plan: 0 to add, 2 to change, 0 to destroy.
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
OK: the two changes expected and no other. Send the PM these lines and /tmp/student-delete-dev-plan.txt
```

**Stop. Send the PM those lines and that file, and wait for the PM's word.** Never send the saved plan.

**2. The apply** (~1 min).
Where: the same terminal, after the PM's word
```bash
student_delete_apply() (
  root="infrastructure/envs/dev"
  saved="${root}/student-delete.tfplan"
  text="/tmp/student-delete-dev-plan.txt"
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; exit 1; fi
  if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; exit 1; fi
  if ! [ -f "$saved" ]; then echo "STOP: there is no saved plan. Make one, and have the PM read it"; exit 1; fi
  trap 'rm -f "$saved" "$text"' EXIT
  trap 'exit 130' INT TERM HUP
  if AWS_PROFILE=debate-admin terraform "-chdir=${root}" apply -input=false student-delete.tfplan; then echo "OK: applied. The saved plan is deleted."; else echo "STOP: the apply did not finish. The saved plan is deleted: plan again, and send the PM what it prints"; exit 1; fi
)
student_delete_apply
```
Success looks like `Apply complete! Resources: 0 added, 2 changed, 0 destroyed.` and `OK: applied. The saved plan is deleted.`

**3. The two roles, read back** (~1 min; read-only).
Where: your Mac, anywhere
```bash
check_cut_worker_roles() {
  local env="$1" account tub worker deployer table index evidence
  account=$(aws sts get-caller-identity --profile debate-admin --query Account --output text) || return 1
  tub="arn:aws:iam::${account}:role/debate-${env}-tub-function"
  worker="arn:aws:iam::${account}:role/debate-${env}-tub-cut"
  table="arn:aws:dynamodb:us-east-1:${account}:table/debate-${env}-tub-cut"
  index="${table}/index/owner-created-at"
  evidence="arn:aws:s3:::debate-${env}-evidence-a7508de8"
  decide() {
    local decision
    decision=$(aws iam simulate-principal-policy --profile debate-admin --policy-source-arn "$2" --action-names "$3" \
      --resource-arns "$4" --query 'EvaluationResults[0].EvalDecision' --output text)
    [ "$decision" = "$1" ] && echo "ok    ${2##*/} $3: $decision" || echo "WRONG ${2##*/} $3 on $4: $decision, not $1"
  }
  decide allowed "$tub" dynamodb:PutItem "$table"
  decide allowed "$tub" dynamodb:Query "$index"
  decide allowed "$tub" lambda:InvokeFunction "arn:aws:lambda:us-east-1:${account}:function:debate-${env}-tub-cut"
  decide implicitDeny "$tub" dynamodb:Query "$table"
  decide implicitDeny "$tub" dynamodb:Scan "$table"
  decide allowed "$tub" dynamodb:DeleteItem "$table"
  decide allowed "$tub" s3:DeleteObject "arn:aws:s3:::debate-${env}-tub-cuts-a7508de8/jobs/example/card.json"
  decide implicitDeny "$tub" s3:DeleteObject "${evidence}/raw/example/file.docx"
  decide implicitDeny "$tub" bedrock:InvokeModel '*'
  decide allowed "$worker" dynamodb:UpdateItem "$table"
  decide allowed "$worker" logs:PutLogEvents "arn:aws:logs:us-east-1:${account}:log-group:debate-${env}-tub-audit:log-stream:example"
  decide implicitDeny "$worker" dynamodb:Query "$index"
  decide implicitDeny "$worker" s3:GetObject "${evidence}/raw/example/file.docx"
  decide implicitDeny "$worker" s3:ListBucket "$evidence"
  decide implicitDeny "$worker" cognito-idp:ListUsers '*'
  decide implicitDeny "$worker" logs:DeleteLogStream '*'
}
check_cut_worker_roles dev
```
Success looks like sixteen lines that start `ok`.

**4. The worker's deploy** (~5 min). Dev's worker is from `d17cd2cc`, without `v1-e09-t43`. The second command says what it runs now.
Where: `$WT`
```bash
cd "$WT"
cut_worker_commit() (
  name="debate-$1-tub-cut"
  case "$1" in dev | prod) ;; *) echo "STOP: say dev or prod"; exit 1 ;; esac
  image=$(aws lambda get-function --profile debate-admin --region us-east-1 --no-cli-pager --function-name "$name" --query Code.ResolvedImageUri --output text) || { echo "STOP: the function could not be read"; exit 1; }
  built_from=$(aws ecr describe-images --profile debate-admin --region us-east-1 --no-cli-pager --repository-name "$name" --image-ids "imageDigest=${image##*@}" --query 'imageDetails[0].imageTags[0]' --output text) || { echo "STOP: the image it runs is not in the repository"; exit 1; }
  echo "${name} runs an image built from ${built_from}"
  if ! printf '%s' "$built_from" | grep -qE '^[0-9a-f]{40}$'; then echo "STOP: that is not a commit alone, so what it holds is not known. Deploy the worker again from a clean checkout"; exit 1; fi
  if ! git cat-file -e "${built_from}^{commit}" 2> /dev/null; then echo "STOP: this checkout does not have that commit. Run git fetch origin, then paste this again"; exit 1; fi
  if git cat-file -e "${built_from}:packages/debate_core/src/debate_core/application/cut_jobs/spending.py" 2> /dev/null; then echo "OK: that commit holds v1-e42-t03"; else echo "STOP: that commit is older than v1-e42-t03. Deploy the worker again before cutting is turned on"; exit 1; fi
  if git grep -q 'def join_passages' "$built_from" -- packages/debate_core/src/debate_core/evidence/paragraph_edges.py 2> /dev/null; then echo "OK: that commit holds v1-e09-t43"; else echo "STOP: that commit is older than v1-e09-t43. Deploy the worker again before cutting is turned on"; exit 1; fi
)
scripts/tub_cut_deploy.sh dev && cut_worker_commit dev
```
Success looks like `Deployed <commit> to dev's cut worker.`, and then `OK: that commit holds v1-e42-t03` and `OK: that commit holds v1-e09-t43`.

**5. The tub's deploy** (~4 min). First, what dev's tub runs now (read-only):
Where: `$WT`
```bash
cd "$WT"
IMAGE=$(aws lambda get-function --profile debate-admin --region us-east-1 --no-cli-pager --function-name debate-dev-tub --query Code.ResolvedImageUri --output text)
TUB_RUNS=$(aws ecr describe-images --profile debate-admin --region us-east-1 --no-cli-pager --repository-name debate-dev-tub --image-ids "imageDigest=${IMAGE##*@}" --query 'imageDetails[0].imageTags[0]' --output text)
if git merge-base --is-ancestor 0876b95 "${TUB_RUNS%%-uncommitted-*}"; then echo "OK: dev's tub runs ${TUB_RUNS}, which holds format 5"; else echo "STOP: dev's tub runs ${TUB_RUNS}. That is a build without v1-e39-t35: stop, and tell the PM"; fi
```
Success looks like `OK: dev's tub runs <commit>, which holds format 5`. It should name `7d419977`, deployed on 2026-12-25, or a later commit. At `STOP:`, stop and tell the PM. Otherwise the deploy:
```bash
cd "$WT"
uv sync --all-packages
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else scripts/tub_deploy.sh dev; fi
```
Success looks like `{"status":"ok"}` and `Deployed <commit> to dev`.

**6. One cut, by the coach.** It costs about $0.10, ADR-0021's planning figure, and at most the $0.75 it reserves. Turn cutting on (seconds):
Where: `$WT`
```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else uv run debate-research tub cutting on --env dev --worker-checked; fi
```
Success looks like `Cutting is on in dev, for you and for the accounts you gave it to.`

Sign in to `https://tub.dev.wfbdebate.com/cut` as the coach. Type one sentence of your own, with nobody's name in it, and paste the link of a public article.
Press *Cut a card* and wait on the page: a minute or two, fifteen at the most. A cut that fails with a reason is still the one job: go on.

**7. Turn cutting off,** as soon as the page shows the card or says that none was cut (seconds).
Where: `$WT`
```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
```
Success looks like `Cutting is off in dev. No new cut starts, and a running one stops before its next article.`

**8. See that the job is there** (seconds; read-only). `JOB` is the 32 letters and digits at the end of the page's address. This prints no sentence and no card.
Where: your Mac, one terminal for steps 8 and 9
```bash
what_a_job_left_in_dev() (
  if ! printf '%s' "$1" | grep -qE '^[0-9a-f]{32}$'; then echo "STOP: that is not a job id"; exit 1; fi
  row=$(aws dynamodb get-item --profile debate-admin --region us-east-1 --no-cli-pager --table-name debate-dev-tub-cut --consistent-read --key "{\"pk\":{\"S\":\"JOB#$1\"},\"sk\":{\"S\":\"JOB\"}}" --projection-expression pk --query 'Item.pk.S' --output text) || { echo "STOP: the table could not be read"; exit 1; }
  files=$(aws s3api list-objects-v2 --profile debate-admin --region us-east-1 --no-cli-pager --bucket debate-dev-tub-cuts-a7508de8 --prefix "jobs/$1/" --query 'length(Contents || `[]`)' --output text) || { echo "STOP: the bucket could not be read"; exit 1; }
  if [ "$row" = None ] && [ "$files" = 0 ]; then echo "GONE: no row in the table and no file in the bucket"; else echo "THERE: row ${row}, files ${files}"; fi
)
JOB=put-the-job-id-here
what_a_job_left_in_dev "$JOB"
```
Success looks like `THERE: row JOB#<the id>, files 2`, or `files 0` for a cut that failed.

**9. Delete it, and see that it is gone.** On its page press *Delete this cut*, then *OK*. The form comes back and says *Your cut is deleted.* Then (seconds; read-only):
Where: the same terminal
```bash
what_a_job_left_in_dev "$JOB"
```
Success looks like `GONE: no row in the table and no file in the bucket`.

**10. What it cost, and that cutting is off** (seconds; read-only).
Where: `$WT`
```bash
cd "$WT"
uv run debate-research tub cutting usage --env dev
uv run debate-research tub cutting status --env dev
```
Success looks like one cut in the total, at about $0.10 and never over $0.75, and `Cutting is off in dev.`

Send the PM every block's output. Then ac5 passes, and the results go in the runbook's *What to record*.

## Follow-up work

* **`v1-e42-t11` needs one more package.** The marks are written by `debate_core.evidence.docx_renderer`, which the coach's own cards use too, and that spec allows
  `debate_core.application` and `debate_workers`. It needs `debate_core.evidence` for a way to leave them out of a web card. The page needs nothing from it.
* **`v1-e42-t10` has half of its page.** Credentials a model wrote are already named as not confirmed. A card with no credentials at all says nothing of it yet, and
  that spec asks for a plain line.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** ACCEPTED as a partial merge at `ea899738`. ac5 is the operator's and stays open, so the Goal stays InProgress.

* **Read:** the whole diff, with the pages, the service, the store, the Terraform and the operator's steps read line by line, and then the coach's
  wording commit, which changes the two sentences, their tests and this report and nothing else.
* **Who can open what.** Every `/cut` path needs the grant, and without it answers as a page that does not exist. The page of a job, its copy, its
  download and its delete all go through one ownership check, so another student's job id answers as an unknown one. A coach sees only
  their own cuts too. A grant taken away stops working within five minutes, as the rest of the site does. Posts need the
  CSRF token and the site's own origin.
* **What leaves the server.** Only a VERIFIED card with its one snapshot. Otherwise the page says the card is no longer available, and the log has the job's id alone. The copy or
  download is recorded first, a failed record gives nothing, and the record holds no text. The schema gains the two names only.
* **The delete.** The files go first and the record last, so a half-failed delete can be tried again. The two IAM deletes are scoped to the cut
  table and to the cut bucket's `jobs/`.
* **Escaping.** The page and the copied HTML escape every value, and the article's link can only be an http or https address.
* **Company wording.** It follows the pinned route, and names Anthropic if either article prompt goes there, as policy 1.27 asks.
* **Tests, in the PM's own copy:** 10,292 passed on `7f2b38f`, and 2,670 passed on `ea899738` merged with `dev` at `ee7198a7`. In each run
  the same 2 failed. Both fail on `dev` alone in that container, and neither is in this task's code. The form's choices also loaded from an install that held only
  the API's requirements and the image's files; the image itself was not built.
* **Merges** cleanly with `dev`, `v1-e09-t39` and `v1-e09-t58` as they stand.

For the operator's steps:

1. **The new landscape image goes first,** through its apply, and then step 1 here. While its digest is in `owner.auto.tfvars` and not applied, step 1's plan
   holds more than two changes and stops. In the other order, the image plan's own check stops on this task's two changes. Either stop is safe.
2. **`git pull --ff-only` in step 1 does not work in a detached checkout,** which the one that applies dev is. Use
   `git fetch origin dev && git switch --detach origin/dev` there.

It can go in the next promotion with cutting off. Prod's tub answers `/cut` as a page that does not exist until prod's later apply gives it the cut settings.
