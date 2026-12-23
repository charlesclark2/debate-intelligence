# Session report: v1-e09-t26-a-markup-candidate-aimed-at-underline-recall

| | |
|---|---|
| Task | `v1-e09-t26-a-markup-candidate-aimed-at-underline-recall` — A card.markup candidate that underlines the right sentences, at about the coach's density |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t26-a-markup-candidate-aimed-at-underline-recall.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t26-a-markup-candidate-aimed-at-underline-recall.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**card.markup 2.1.0 and its rule are built and tested, and the recording blocks are rehearsed. No model has been
asked.** Next, the operator records three samples of each arm on dev. The Goal stays InProgress.

* **The aim is the right sentences.** The coach says "usually around 50% of the selection", with the right sentences
  before the number. 2.0.0 underlines 0.55 of a cut, but 41% of the sentences it marks have no underlining by the
  coach, and it misses 29% of the ones the coach did underline.
* **One new wording on three models:** Sonnet 4.6, Sonnet 5.5 at medium and Sonnet 5.6 at medium.
* **The seven conditions were committed before the prompt existed** (`16e9ebd`, then `aa70752`), and do not change.
* **Dev costs about $7 to $12,** and held-out $1 to $3.50 more. The 5.5 and 5.6 figures are estimates.
* **Nothing moves dev or prod.**

## The rulings of 2026-12-23

| Subject | Ruling | Where it is |
|---|---|---|
| Share | 0.35 to 0.55. The coach's 0.50 is a target and not a ceiling, and precision decides | Condition 4 |
| Conditions | The seven, in place of `v1-e09-t13`'s Q6, committed before any recording and not changed after | `markup_choice_rule.py` |
| Arms | One wording on Sonnet 4.6 and Sonnet 5.5 at medium. **The coach then added Sonnet 5.6 at medium** as a third dev arm, always sent explicitly, with its cut-off answers counted | Section 2 |
| Baseline | `v1-e09-t18`'s 2.0.0 samples 4 to 6, held-out included | Section 3 |
| Samples | Three an arm on dev, then three on held-out for the best | Section 5 |
| Which arm | The highest F1. When others are within 0.02, Sonnet 4.6 if it is one of them, else the cheapest | `markup_choice_rule.py` |
| No arm meets conditions 1 to 5 on dev | Stop, and bring the figures to the PM | |
| Budget | **The coach accepts going over $10 a day:** a block may set $20 for its own commands. The monthly $100 stays, and $3 is kept for the coach | The blocks |
| Days | Any day, for a recording that writes only to the Mac. All three dev arms may run today | |
| Re-underlined cards | They stay with `v1-e09-t39` | |
| Two files, and the spec | Accepted, and amended on this branch | The spec |

## The coach's answer

Asked in this session on 2026-12-23, beside the figures in the next section. The coach's words, unedited:

> 1. Honestly, there isn't a distinct standard for the amount of a card which should be underlined. At the minimum, it
>    should include the claim and warrant behind a given card's intended tagline. A good card is usually around 50% of
>    the selection.
> 2. Yes, longer selected cards tend to have less underlining because claims and warrants are being derived from
>    multiple paragraphs. Uniqueness cards also tend to have less underlined because they're trying to describe the
>    state of the status quo. Kritik cards tend to have more underlining.
> 3. The tool should probably aim for my answer. I notice some which are off right now: Answers has way too wide of a
>    range, but I'd argue it's probably closer to 50%. The others seem fine on their length targets, but we should
>    prioritize the right sentences in a card being underlined rather than a pure numerical amount.

Question 1 was how much of a card should be underlined. Question 2 was whether that differs by type or length.
Question 3 was which the tool should aim for if the answer differs from the golden cards: the answer, or the cards.

**What the coach was shown:** the share of each golden card's words the coach underlined, on all 30 cards.

| Card type | Cards | Average | Lowest to highest | Typical length |
|---|---|---|---|---|
| Uniqueness | 3 | 52% | 42% to 67% | 429 words |
| Answers | 9 | 41% | 4% to 74% | 355 words |
| Link | 6 | 36% | 16% to 47% | 693 words |
| Impact | 7 | 32% | 14% to 51% | 446 words |
| Internal link | 5 | 32% | 13% to 48% | 622 words |
| **All** | **30** | **38%** | **4% to 74%** | |

By length: 50% on the ten shortest cards (117 to 355 words), 34% on the middle ten (364 to 623), 29% on the ten
longest (625 to 2,020).

**Where the answer and the golden cards disagree:**

* **Amount.** The coach says about 50%, and the golden cards average 38%. The scores are taken against the cards.
* **Uniqueness.** The coach says less, and the three golden cards have the most. Three cards settle nothing.
* **Answers.** The coach says nearer 50%. `pf-010`, at 4%, is one of the four weak cards `v1-e09-t39` holds.
* **Kritik.** The coach says more. The golden set has none.

## Proposal, as ruled

Sections 1, 3 and 6 are as proposed. Sections 2, 4, 5 and 7 carry the rulings.

### 1. Where 2.0.0 over-underlines

Measured offline on the 89 cuts it did not refuse, from `v1-e09-t18`'s saved answers. "Extra" is a word the tool
underlined and the coach did not. "Coach" is the coach's underlining inside the tool's own cut.

**It is mostly whole sentences the coach skipped.**

| Where the extra words are | Share of them | Dev only |
|---|---|---|
| Sentences in the coach's card that the coach left bare | 49% | 43% |
| Sentences the coach did not cut at all | 26% | 25% |
| Sentences the coach underlined in part | 25% | 32% |

* **It marks whole sentences almost always:** 726 of the 788 it marked. The coach underlined only part of 241 of the
  788, and the tool marked 209 of those whole.
* **The second row starts in card.select,** which cut passages the coach did not. Markup can only leave them bare.

| Card type | Cards | Tool | Coach | Precision | Recall | Extra words in sentences the coach left bare or uncut |
|---|---|---|---|---|---|---|
| Internal link | 5 | 0.63 | 0.48 | 0.59 | 0.70 | 75% |
| Impact | 7 | 0.61 | 0.38 | 0.52 | 0.47 | 77% |
| Answers | 9 | 0.56 | 0.29 | 0.42 | 0.66 | 81% |
| Link | 6 | 0.48 | 0.33 | 0.49 | 0.53 | 58% |
| Uniqueness | 3 | 0.36 | 0.26 | 0.48 | 0.57 | 92% |

| Length of the tool's cut | Cuts | Tool | Coach | Precision | Extra words in sentences the coach left bare or uncut |
|---|---|---|---|---|---|
| Under 300 words | 31 | 0.69 | 0.42 | 0.56 | 60% |
| 300 to 499 | 29 | 0.49 | 0.27 | 0.44 | 81% |
| 500 or more | 29 | 0.43 | 0.28 | 0.40 | 77% |

* **Short cuts are the only group well over the coach's 50%.** Longer cuts are under it, but less precise.
* **No few cards cause it.** The largest holds 7% of the extra words.

**What fixing each part would be worth,** scored on the same answers:

| Underlining | Precision | Recall | F1 | Share underlined |
|---|---|---|---|---|
| 2.0.0 as recorded | 0.484 | 0.585 | 0.490 | 0.55 |
| Every sentence the coach left bare or uncut, dropped | 0.766 | 0.585 | 0.629 | 0.34 |
| Partly underlined sentences trimmed to the coach's words | 0.571 | 0.585 | 0.531 | 0.48 |
| Sentences dropped at random, to the coach's 50% | 0.487 | 0.536 | 0.473 | 0.51 |
| Every word of the cut | 0.347 | 0.774 | 0.442 | 1.00 |

**Choosing sentences is worth over three times what trimming them is.** Underlining less at random makes F1 worse and
leaves precision where it was. The pass rule below is built on that.

### 2. The arms

| Arm | Prompt | Model | Why |
|---|---|---|---|
| Wording only | card.markup 2.1.0 | Sonnet 4.6, dev's route | The cheapest, and dev's route would not move |
| Wording and model | card.markup 2.1.0 | Sonnet 5.5, effort medium | The best evidence of a model that picks better: on 1.3.0 its held-out underline precision was 0.602 against Sonnet 4.6's 0.435 on 1.1.0, resolved, on version 1 of the set |
| Wording and the newest model | card.markup 2.1.0 | Sonnet 5.6, effort medium | The coach's decision. No markup was ever recorded on it, and in `v1-e09-t36` it selected no better than 5.5 |

**One wording, from 2.0.0, changing only the lines on what and how much to underline:**

* Find the tag's claim and its warrant first, and underline the sentences that carry them, wherever they are.
* Leave a sentence bare when it only gives background, repeats a point or introduces a source. In a long card, whole
  paragraphs may stay bare.
* Underline a phrase, not the sentence, when only part of it carries the argument.
* "Usually less than half" becomes the coach's "usually around half", less in a long card, and never a quota.

The highlight lines, the labels, the answer format and the sentence rule stay 2.0.0's.

**Left out, and why:**

* **2.0.0's own wording on 5.5, and effort high.** They would explain a result, not change the decision.
* **Card types.** card.markup is not told the type, so this would need code. The set has three uniqueness cards and no
  kritik card to test it on.
* **A code check that asks again outside a set share.** The coach puts the right sentences before the number.

### 3. The baseline

**Yes: the committed golden-2 samples 4 to 6 of 2.0.0 can serve, held-out included.** Nothing needs recording again.

* All three replayed figure for figure from this checkout on 2026-12-23.
* They hold all 30 cards three times on version 2, with dev's typed card.select (1.4.0, Sonnet 5.5, effort high).
* Candidate sample N reuses baseline sample N's cuts through `--reuse`, so both arms mark up the same passages and only
  markup is paid for.
* **Limits:** they were recorded on 2026-12-23, so a later change on a provider's side would count as the
  candidate's. They cover typed cuts only.

### 4. The pass rule

Fixed before any recording. Paired on all 30 cards, three samples each, with 95% intervals by article.

| | Condition | Baseline | Where the number comes from |
|---|---|---|---|
| 1 | Underline precision is up, its interval above zero | 0.484 | Underlining less at random leaves it unchanged, so only better choices raise it |
| 2 | Underline F1 is not below the baseline's | 0.490 | Every word of the cut scores 0.442, so this also beats that |
| 3 | Underline recall falls by at most 0.05 | 0.585 | What thinning at random to the coach's 50% costs. It keeps about three quarters of the gain over 1.1.0's 0.375 |
| 4 | The average share underlined is 0.35 to 0.55 | 0.553 | The PM's band around the coach's 50%, which is reported beside it. 0.35 is what the coach underlined in the same cuts |
| 5 | At most 2 of 30 cards are over three quarters underlined | 5 | Stops a good average from hiding full cards |
| 6 | On held-out, neither precision nor F1 is below the baseline's | 0.508, 0.492 | As `v1-e09-t18`'s clause 4 |
| 7 | At most 3 of 90 cuts refused, and no unsupported text | 1, 0 | As `v1-e09-t18`'s clause 6 |

* **Condition 1 needs a rise of about 0.03 to 0.05.** Differences between samples of the same prompt imply an interval
  of at least ±0.03 at three samples an arm, and `v1-e09-t18`'s was ±0.046.
* **Passing puts a dev move to the PM.** It moves nothing.
* **Also reported, never judged:** highlighting, selection F1, stretches ending mid-sentence, scores by type and length,
  and the scores without `pf-010`.

**`v1-e09-t13`'s Q6, derived again the same way on version 2, is not used,** by the PM's ruling. It would have been: held-out underline
recall at least 0.543, selection F1 at least 0.652 (0.662 minus 0.01), refused at most 1 of 90, unsupported text 0. A
precision fall over 0.10 goes to the PM. It allows no recall to be traded for
better choices, does not look at density, and its selection F1 test is empty when both arms share their cuts.

### 5. Samples, cost, time and budget

| Step | Calls | Cost | Time | Cap a sample |
|---|---|---|---|---|
| Dev, Sonnet 4.6: 20 cards, three samples | 60 | $1.80 | 7 minutes | $1.00 |
| Dev, Sonnet 5.5 | 60 | $1.80 to $3.70 | 15 to 30 minutes | $1.75 |
| Dev, Sonnet 5.6 | 60 | $3.20 to $6.70 | 30 to 75 minutes | $3.00 |
| Held-out, the best arm: 10 cards, three samples | 30 | $0.90 to $3.40 | 4 to 40 minutes | Set with its block |
| **Total** | **210, plus repairs** | **$7.70 to $15.60** | **about 1 to 2.5 hours** | |

* **Sonnet 4.6's figures are measured** on 2.0.0.
* **Sonnet 5.5's are estimates:** it has never answered in this format. The range runs from its 1.1.0 answers (2,015
  output tokens) to its 1.3.0 answers (4,681).
* **Sonnet 5.6's are rougher:** 5.5's range times 2.2, how much more it wrote than 5.5 on card.select at high. Its first
  sample will show the real cost.
* **Which arm goes to held-out** is read from dev alone: conditions 1 to 5 on the averages, with no interval, and at most
  1 of 20 cards over three quarters underlined.

**Dev's budget, read on 2026-12-23 before any recording here:** $5.14 spent today, which leaves $14.86 of $20. The
month to date has $17.88 left, and gains about $3.23 a day.

* **Each sample starts only when its cap and $3 are both left,** today and in the month to date.
* **All three dev arms should fit today** unless 5.6 is near the top of its range. Held-out may need to wait a day.

### 6. The cards the coach re-underlined

**Recommended: do not score on them here.**

* **Only one is in the golden set,** `ld-019`, and it already counts. The other cards of the PM's audit are not in the
  repository, and I have not read them.
* **They lean towards the tool.** The coach started from the tool's underlining, so what was left alone may be
  agreement or only not changed.
* Each needs a saved page, a name review and a fixture, which is `v1-e09-t39`'s work. Added there, for underlining only,
  they would help the next comparison.

### 7. Files outside the spec's packages

| File | Change | When |
|---|---|---|
| `packages/debate_core/src/debate_core/application/card_selection.py` | One entry: 2.1.0 uses sentence rule 1. Without it the version is refused before any call | With the prompt |
| `packages/debate_core/tests/evidence/test_labelled_markup.py` | One existing test lists the labelled versions as 2.0.0 alone. In the spec's packages, but outside this task's test limit | With the prompt |
| `config/profiles/dev.toml`, and the setting's test | The version dev marks up with | Only on a ruling to move dev |
| `config/model_routing.dev.yaml`, `candidate_routing.claude-5-6.yaml` and their tests | A card.markup route | Only if the 5.5 or 5.6 arm wins and the PM moves dev |

* `v1-e42-t03` and `v1-e41-t40` had both merged before the sync, and neither edit here is cut job code.
* The 5.5 and 5.6 arms' routing files are copies outside the checkout, as `v1-e09-t36` did. The committed 5.5 file sends
  card.select at effort medium, which is not dev's, and the committed 5.6 file moves card.select.
* The rule and its table go in a module of their own in `tests/evals/card_spans`, so no script changes.

**New tests, two:**

| Test | What it protects |
|---|---|
| Each condition fails alone just past its edge | A rule that passes a candidate it should not |
| 2.1.0 differs from 2.0.0 only in the underlining lines | A change to highlighting or the answer format slipping in |

## What was built

* **`prompts/card/markup@2.1.0.md`,** from 2.0.0. One line on underlining became five: start from the tag's claim and its
  warrant; leave a sentence bare unless the card would prove its tag less well without it; take a phrase when only part
  of a sentence is needed; let whole paragraphs of a long card stay bare; and about half as a guide, never a quota.
* **`tests/evals/card_spans/markup_choice_rule.py`,** the seven conditions and dev's choice of arm. It reads reports
  alone, and refuses an arm that marked up other cuts, lacks a sample or was scored on another golden set. On the
  committed reports it gives `v1-e09-t18`'s published figures.
* **One entry in `card_selection.py`,** so 2.1.0 is shown with sentence rule 1.

**The wording comes from the dev cards only.** Seven dev cards were read beside the coach's and the tool's marks, with
held-out cards left out by the script. The new lines share no run of five words with any dev article or tag. Held-out was
not checked for this, because that would open it.

### The recording blocks, rehearsed

Run exactly as printed below, with a scratch home folder, every socket blocked, and stand-ins for `aws` and the models:

| Case | What it did |
|---|---|
| Each arm, everything in place | `exit=0` on samples 4, 5 and 6. Every replay reproduced its recording |
| What was asked | 60 markups an arm, on the right model and effort. All cuts came from the baseline |
| An answer cut off at max_tokens (Sonnet 5.6) | Saved, repaired and counted |
| A sample left half done, then run again | Asked only for the one missing answer |
| Another `DEBATE_` setting, or the daily budget at another value | `STOP`, naming it |
| No AWS session | `STOP`, with the sign-in command |
| $5.76 left where $6.00 is needed | `STOP before sample 4` |

**Not tested, because it needs a live call:** the AWS session, the Claude API key, and how well any model answers the
new wording. The rehearsal's scores are invented.

### The first recording, stopped on 2026-12-23

The operator ran block 1 (Sonnet 4.6 on dev). Sample 4 stopped at `exit=2` on its 1.00 USD cap, and samples 5 and 6 did
not start. It spent 0.735 USD: 0.497 on 17 first answers and 0.238 on 8 repairs. No answer was cut off at `max_tokens`.

* **Cause: the rationale was too long.** Its limit is 1,000 characters. In 9 of the 17 first answers it ran from 1,009 to
  1,380, and that was the only fault found in them. Seven were repaired, one (`pf-024`) was refused after its repair, and
  the cap stopped the last one's repair (`policy-006`).
* **2.0.0 was already near the limit:** its longest rationales in samples 4, 5 and 6 are 908, 964 and 1,034 characters,
  and 1 of its 90 first answers was over. Neither version tells the model the limit. That 2.1.0's longer instructions
  make the model explain itself at more length is inferred, not tested.
* **Partial scores were seen before any fix.** On the 15 cards that finished and were not refused, against 2.0.0's sample 4
  on the same cards: precision 0.434 to 0.456, recall 0.587 to 0.616, average share 0.586 to 0.560. This is part of one
  sample, so it decides nothing.

Blocks 1 to 3 below are on hold until the PM rules on the rationale's length. The pass rule has not changed.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-markup-candidate-aimed-at-underline-recall` | Built, tests pass | Waits for the recordings |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: each new version is registered and locked, with tests shown failing first | PASS | Red, then green: 10 of the rule's 12 cases failed with every condition made to hold; the version test failed with 2.1.0 unregistered; the lock check named it unlocked; the wording test failed with a highlight line changed. 2.0.0 and earlier are unchanged |
| ac2: before any recording, the coach's answer is recorded and the PM has ruled | PASS | Both are above, and in the spec |
| ac3: the arms are recorded, compared and read against the ruled conditions | NOT RUN | The operator records, below |
| Node: `pytest tests/evals/card_spans -k markup` | PASS | 227 passed in 9 s |

## Checks run

| Command | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | Exit 0. 200 test files, 7,070 passed in 289 s; then 4 slow files, 12 passed in 22 s |
| `ruff format --check .`, `ruff check .`, `pyright` (whole project), `lint-imports`, `check_thin_handlers.py` | All pass. 24 contracts kept |
| `lock_prompts.py --check`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK |
| `run_card_span_eval.py --as-recorded` on the three committed 2.0.0 samples | Each reproduces its report |

**Left to CI:** 13 test files, 183 tests, in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. `ci` must be green before the merge.

**Tests added: 2, in 13 cases. Removed: 0. Seconds added: 0.2.**

## Files changed

* **`prompts/card`, `prompts.lock.json`:** 2.1.0 and its lock entry.
* **`packages/debate_core`:** one entry in `card_selection.py`, and `test_labelled_markup.py`.
* **`tests/evals/card_spans`:** the rule and its test file.
* **`plan_specs`:** this task's spec, amended with the rulings. **`docs`:** this report.

## Deviations from the spec

* **`test_labelled_markup.py` changed by three lines, where the ruling said one.** Two list the labelled versions, and one
  used 2.1.0 as its example of an unknown version, which is now 2.2.0.

## Decisions and assumptions

* **Held-out was looked at.** Section 1's totals include the held-out cards. The wording will be written from the dev
  cards, which show the same pattern: 68% of dev's extra words are in sentences the coach left bare or uncut.
* **The shares by type and length count words,** and the scores and the shares beside them in the "worth" table count
  characters, as the harness does. The two agree to within 0.01 on the averages.

## Operator follow-ups

**Run the three blocks one at a time, in this order.** Everything goes under `~/.debate-intelligence/t26-markup-choice/`,
and nothing in the repository changes. The commands need the Claude API key for Sonnet 5.5 and 5.6, and an AWS session.

**Success, for each:** `sample 4 exit=0`, `sample 5 exit=0` and `sample 6 exit=0`. Paste back everything it prints.

* **`STOP`** says why, and no further call is made.
* **`exit=1`:** a card quoted text its source does not hold. Paste it, and stop.
* **`exit=2`:** it stopped before scoring, and the line above says why. Paste it.
* **If it is interrupted, or stops for budget,** run the same block again. Saved answers are reused, not paid for twice.

### 1. Dev, Sonnet 4.6

About $1.80 and 7 minutes. Each sample is capped at $1.00 and needs $4.00 left.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
T=${HOME}/.debate-intelligence/t26-markup-choice
Q=${HOME}/.debate-intelligence/t18-spans-by-id
F=${W}/config/model_routing.dev.yaml
if env | grep '^DEBATE_' | grep -qvx 'DEBATE_MODELS__BUDGET_USD_DAILY=20'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep '^DEBATE_' | grep -vx 'DEBATE_MODELS__BUDGET_USD_DAILY=20' | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  for N in 4 5 6; do
    C=${T}/cuts-sample-${N}/cassettes
    O=${T}/sonnet-4-6-dev-sample-${N}/cassettes
    B=$(DEBATE_ENV=dev DEBATE_MODELS__BUDGET_USD_DAILY=20 uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.00 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before sample ${N}: dev has under 4.00 USD left today or in the month to date [${B}]"; break
    fi
    echo "sonnet-4-6 sample ${N}: dev budget left ${B#* } USD"
    mkdir -p ${C}/complex_reasoning
    cp -R ${Q}/labels-sample-${N}/cassettes/complex_reasoning/card.select ${C}/complex_reasoning/
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.1.0 --sample ${N} --routing-file ${F} --cassettes ${O} --detail ${T}/detail)
    DEBATE_MODELS__BUDGET_USD_DAILY=20 "${R[@]}" --model-mode record --max-cost 1.00 "${P[@]}" --reuse ${C} && "${R[@]}" --reports ${T}/reports
    X=$?
    python3 -I -c 'import json,pathlib,sys; print("answers cut off at max_tokens:", sum("max_tokens" in p["msg"] for f in pathlib.Path(sys.argv[1]).rglob("*.json") for p in json.loads(f.read_text())["response"].get("problems", [])))' ${O}
    echo "sonnet-4-6 sample ${N} exit=${X}"
    [ ${X} = 0 ] || break
  done
fi
```

### 2. Dev, Sonnet 5.5 at medium

About $1.80 to $3.70 and 15 to 30 minutes. Each sample is capped at $1.75 and needs $4.75 left.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
T=${HOME}/.debate-intelligence/t26-markup-choice
Q=${HOME}/.debate-intelligence/t18-spans-by-id
F=${T}/routing-sonnet-5-5/routing.yaml
if env | grep '^DEBATE_' | grep -qvx 'DEBATE_MODELS__BUDGET_USD_DAILY=20'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep '^DEBATE_' | grep -vx 'DEBATE_MODELS__BUDGET_USD_DAILY=20' | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${F:h}
  cp ${W}/config/model_pricing.yaml ${F:h}/model_pricing.yaml
  cp ${W}/config/model_routing.dev.yaml ${F}
  printf '  card.markup:\n    provider: anthropic_api\n    model_id: claude-sonnet-5-5\n    max_tokens: 16384\n    timeout_seconds: 600\n    effort: medium\n' >> ${F}
  for N in 4 5 6; do
    C=${T}/cuts-sample-${N}/cassettes
    O=${T}/sonnet-5-5-dev-sample-${N}/cassettes
    if [ "$(grep -A5 '^  card.markup:' ${F} | grep -cxE '    model_id: claude-sonnet-5-5|    effort: medium')" != 2 ]; then
      echo "STOP before sample ${N}: ${F} does not send card.markup to claude-sonnet-5-5 at effort medium"; break
    fi
    B=$(DEBATE_ENV=dev DEBATE_MODELS__BUDGET_USD_DAILY=20 uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.75 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before sample ${N}: dev has under 4.75 USD left today or in the month to date [${B}]"; break
    fi
    echo "sonnet-5-5 sample ${N}: dev budget left ${B#* } USD"
    mkdir -p ${C}/complex_reasoning
    cp -R ${Q}/labels-sample-${N}/cassettes/complex_reasoning/card.select ${C}/complex_reasoning/
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.1.0 --sample ${N} --routing-file ${F} --cassettes ${O} --detail ${T}/detail)
    DEBATE_MODELS__BUDGET_USD_DAILY=20 "${R[@]}" --model-mode record --max-cost 1.75 "${P[@]}" --reuse ${C} && "${R[@]}" --reports ${T}/reports
    X=$?
    python3 -I -c 'import json,pathlib,sys; print("answers cut off at max_tokens:", sum("max_tokens" in p["msg"] for f in pathlib.Path(sys.argv[1]).rglob("*.json") for p in json.loads(f.read_text())["response"].get("problems", [])))' ${O}
    echo "sonnet-5-5 sample ${N} exit=${X}"
    [ ${X} = 0 ] || break
  done
fi
```

### 3. Dev, Sonnet 5.6 at medium

About $3.20 to $6.70 and 30 to 75 minutes. Each sample is capped at $3.00 and needs $6.00 left.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
T=${HOME}/.debate-intelligence/t26-markup-choice
Q=${HOME}/.debate-intelligence/t18-spans-by-id
F=${T}/routing-sonnet-5-6/routing.yaml
if env | grep '^DEBATE_' | grep -qvx 'DEBATE_MODELS__BUDGET_USD_DAILY=20'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep '^DEBATE_' | grep -vx 'DEBATE_MODELS__BUDGET_USD_DAILY=20' | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${F:h}
  cp ${W}/config/model_pricing.yaml ${F:h}/model_pricing.yaml
  cp ${W}/config/model_routing.dev.yaml ${F}
  printf '  card.markup:\n    provider: anthropic_api\n    model_id: claude-sonnet-5-6\n    max_tokens: 16384\n    timeout_seconds: 600\n    effort: medium\n' >> ${F}
  for N in 4 5 6; do
    C=${T}/cuts-sample-${N}/cassettes
    O=${T}/sonnet-5-6-dev-sample-${N}/cassettes
    if [ "$(grep -A5 '^  card.markup:' ${F} | grep -cxE '    model_id: claude-sonnet-5-6|    effort: medium')" != 2 ]; then
      echo "STOP before sample ${N}: ${F} does not send card.markup to claude-sonnet-5-6 at effort medium"; break
    fi
    B=$(DEBATE_ENV=dev DEBATE_MODELS__BUDGET_USD_DAILY=20 uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=6.00 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before sample ${N}: dev has under 6.00 USD left today or in the month to date [${B}]"; break
    fi
    echo "sonnet-5-6 sample ${N}: dev budget left ${B#* } USD"
    mkdir -p ${C}/complex_reasoning
    cp -R ${Q}/labels-sample-${N}/cassettes/complex_reasoning/card.select ${C}/complex_reasoning/
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.1.0 --sample ${N} --routing-file ${F} --cassettes ${O} --detail ${T}/detail)
    DEBATE_MODELS__BUDGET_USD_DAILY=20 "${R[@]}" --model-mode record --max-cost 3.00 "${P[@]}" --reuse ${C} && "${R[@]}" --reports ${T}/reports
    X=$?
    python3 -I -c 'import json,pathlib,sys; print("answers cut off at max_tokens:", sum("max_tokens" in p["msg"] for f in pathlib.Path(sys.argv[1]).rglob("*.json") for p in json.loads(f.read_text())["response"].get("problems", [])))' ${O}
    echo "sonnet-5-6 sample ${N} exit=${X}"
    [ ${X} = 0 ] || break
  done
fi
```

### 4. For the session: which arm goes to held-out

Offline, a few seconds. It prints each arm's conditions and names the arm, or none.

```zsh
R=${HOME}/.debate-intelligence/t26-markup-choice/reports
.venv/bin/python -m tests.evals.card_spans.markup_choice_rule --split dev --arm "Sonnet 4.6" ${R}/*anthropic*__dev__*.json --arm "Sonnet 5.5" ${R}/*+claude-sonnet-5-5__dev__*.json --arm "Sonnet 5.6" ${R}/*+claude-sonnet-5-6__dev__*.json
```

The held-out block is written once an arm is named.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
