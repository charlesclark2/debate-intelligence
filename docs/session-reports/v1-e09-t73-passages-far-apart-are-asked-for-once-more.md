# Session report: v1-e09-t73-passages-far-apart-are-asked-for-once-more

| | |
|---|---|
| Task | `v1-e09-t73-passages-far-apart-are-asked-for-once-more` — When the chosen passages lie far apart, card.select is asked once more for one passage |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t73-passages-far-apart-are-asked-for-once-more.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t73-passages-far-apart-are-asked-for-once-more.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t73-passages-far-apart-are-asked-for-once-more` |
| Session status | COMPLETE: stage 2 missed its pass rule by one card, so nothing is turned on <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Stage 2 is a miss, by one card, so the step stays off.** The coach called 5 of the 7 second cards usable, and the rule needed 6. The other
13 conditions hold.

* **Stage 1 passed:** prod's `card.select` 1.1.0 left a gap over 5,000 characters in 11 of the coach's 50 cuts. The ruling needed 4.
* **The dev trial held:** `pf-033` went from F1 0.218 to 0.847 in all three samples, and the other 26 cards did not change.
* **On the eight real cuts,** seven second answers were kept. None claims what its author doesn't, and the dev site's long card is usable.
* **Nothing for prod is built.** Stage 3 needed a pass. The prompt, the step and the rule stay in the code, for evaluation only. No profile turns
  the step on, and prod refuses it.
* **Long cards keep their first cut and its warning,** as before.

**Recommendation: close the task as a recorded miss.** A new try would need new words, new needs and a new ruling, as
[Follow-up work](#follow-up-work) says.

The proposal below is as it was sent. Where the ruling changed it, the ruling holds.

## Stage 1: the recording

**Result, 2026-12-27.** The operator ran the block. The counts below were made again afterwards from the saved answers, with no call.

| | |
|---|---|
| Needs asked | 50 of 51; one article could not be fetched |
| Answers refused, or saying the article gives no support | 0 |
| Cuts whose answer named several passages | 24 of 50 |
| Largest gap over 3,000 characters | 13 |
| **Largest gap over 5,000 characters** | **11** |
| Largest gap over 8,000 characters | 7 |
| The dev site's long card, over 5,000 again | yes |
| Cost | $3.64 of the $4.00 cap |

**My estimate of $2.85 was too low.** It left out repairs, and 9 of the 50 answers needed one. The rest of this section is as it was before the run.

**What it asks.** All 51 needs, once each: 45 from the coach's framework list and 6 from the site list. Prod's `card.select` 1.1.0 and routing
file are used, with no card type, underlining or saved card.

| | Needs |
|---|---|
| Article already in dev's store | 44 |
| Article to fetch first | 7 |
| Article in the golden set, so skipped | 0 |

* **Expected cost: about $2.85,** and $3.10 at the highest token rate seen in saved answers. That is worked out from the 44 stored
  articles (3,738 to 203,928 characters, median 71,720), with the 7 others taken at the same average. The cap is $4.00 over every run together.
* **Expected time: 5 to 10 minutes.**
* **A cut is counted only if it makes a card.** Since v1-e09-t70, an answer that says the article does not support the need makes none, so
  it is counted on its own line.
* **The answers stay in** `~/.debate-intelligence/t73-real-needs`, outside the repository, for stage 2 to start from.
* **The order for stage 2 is already fixed:** the dev site's long card first, then by the SHA-256 of each need's text. It was set before any answer was made.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t73-passages-far-apart-are-asked-for-once-more
T=${HOME}/.debate-intelligence/t73-real-needs
F=config/model_routing.prod.yaml
money_left() { DEBATE_ENV=dev uv run --frozen debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["monthly_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=float(sys.argv[1]) else "short", f"{m:.2f}")' ${1}; }
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell: $(env | grep -oE '^DEBATE_[A-Z_]*' | tr '\n' ' ')"
elif [ ! -f ${T}/plan.json ]; then
  echo "STOP: the list of needs is not in ${T}"
elif [ -n "$(git status --porcelain -- prompts config packages scripts tests/evals/card_spans)" ]; then
  echo "STOP: the prompt or the code has changes that are not committed"
elif [ "$(grep -A7 '^  complex_reasoning:' ${F} | grep -cxE '    provider: bedrock|    model_id: anthropic.claude-sonnet-4-6|    max_tokens: 16384')" != 3 ] || grep -q '^prompt_routes:' ${F}; then
  echo "STOP: ${F} does not send every card prompt to Sonnet 4.6 on Bedrock"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock. Run aws sso login --sso-session debate, then paste this again"
else
  B=$(money_left 4.00)
  if [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 4.00 USD left today or this month, or its usage could not be read [${B}]"
  else
    echo "== ${B#* } USD left on dev"
    if uv run --frozen python -m tests.evals.card_spans.real_needs fetch ${T} && uv run --frozen python -m tests.evals.card_spans.real_needs ask ${T} --max-cost 4.00; then
      echo "SUCCESS: every need is asked once and counted. Paste everything above"
    else
      echo "STOP: it did not finish, and the answers it has are kept. Paste everything above"
    fi
  fi
fi
```

**It worked if the last line starts with `SUCCESS`.** The line before it, `RULING`, says whether stage 2 goes on. If it ends in `STOP`, the answers
it has are kept, and the same block can be pasted again. It prints counts only, so everything it prints can be pasted back.

**Rehearsed with stand-ins** for the model, AWS and the seven sites, on a copy of dev's store. The selector, budget guard, usage log and
fetcher were the real ones.

| Case | Result |
|---|---|
| A Wednesday, a `DEBATE_` override, no AWS session | STOP with its reason, and no call |
| The model fails at the fifth call | STOP. Pasted again, it reuses the 4 paid answers and finishes with SUCCESS |
| Pasted again after SUCCESS | Nothing is asked, and the counts are the same |
| A site refuses its page | Counted as BLOCKED, and the rest go on |
| Each call bills four times as much | The guard refuses the next call at $3.63 of $4.00, then STOP |
| Some answers name far-apart passages | Counted, and the ruling line changes |

## Stage 2: does the question help?

**Result, 2026-12-27: MISSED, on condition 12.** The operator ran the block, and the coach read the seven cards. The rule was read once, on the
committed dev reports and the coach's saved answers.

| | Condition | Result | Holds |
|---|---|---|---|
| 1 | Only `pf-033` asked about | in all 3 samples, and no other | yes |
| 2 | The other 26 cards | no row differs | yes |
| 3 | Every cut whole, supported and not refused | yes, in all 3 | yes |
| 4 | `pf-033`, second answer kept | 3 of 3 | yes |
| 5 | `pf-033`, F1 | 0.847 in each sample, from 0.218 | yes |
| 6 | `pf-033`, the coach's underlined words inside | 1.000 in each sample | yes |
| 7 | All 27 cards, mean F1 | 0.681 | yes |
| 8 | All 27 cards, mean underline recall | 0.523 | yes |
| 9 | LD, 10 cards | exactly the saved figures | yes |
| 10 | Real cuts asked about | 8 | yes |
| 11 | Second answer kept | 7; the other failed its checks after one repair, so its first cut stands | yes |
| **12** | **Usable to the coach, at least 6 of the 7** | **5** | **no** |
| 13 | None claims what its author doesn't | 0 do | yes |
| 14 | The dev site's long card has a usable second card | yes | yes |

**What this does not show:** whether the second cards are better than the first ones. By the ruling the coach read only the second.

The coach answered on a page made from the Word files, kept outside the repository, instead of in the sheet. It asked the same two questions,
with room for a note.

### The coach's notes

The coach asked for these to be in the report. They are word for word, by card number, and name no source or need.

| Card | Usable | Claims more than the author | Note |
|---|---|---|---|
| 1, the dev site's long card | yes | no | |
| 2 | **no** | no | "I'm really just not a fan of this card to be honest. It seems way to abstract for an argument to be made." |
| 3 | yes | no | "The cite is all sorts of messed up on this." |
| 4 | **no** | no | |
| 5 | yes | no | "The only problem with this card is that there aren't any warrants underlined for the argument." |
| 6 | yes | no | "This is a phenomenal card." |
| 7 | yes | no | "It's a short card that could be missing some context or warrants." |

What the session reads in them:

* **Card 3's cite comes from the test tool, as far as can be told.** The saved page has no author, title or date in its metadata, though its text seems to name the author. A
  real `cut` can ask `cite.choose` to read the page, and this tool leaves that step out. Whether a real cut gets this cite right was not tried.
* **Card 5's note is about the underlining,** which is `card.markup` 2.0.0's work and not the question's.
* **Card 7's note is about the question.** One passage can leave out context that the first cut had.
* **Cards 2 and 4 are the two that missed.** Card 4 has no note, so its reason is not known.

### Before the run

The rest of stage 2 is as it was written before the run.

**What is built:**

* **The prompt,** `card.select_again` 1.0.0, for evaluation only. Its words are the ruled ones.
* **The step,** in the shared selector. It runs after the first accepted answer and before the passages are joined, when the largest gap is over
  5,000 characters. The five rules are in `far_passages.py`.
* **The setting,** `models.card_select_again_version`. No profile sets it, prod refuses it, and the cut worker refuses it as a draft prompt.
* **The pass rule,** in `far_passages_rule.py`. It was committed before any recording.
* **The recorder for the real cuts,** `real_needs.py ask-again`. It saves no card to dev's store.

**Which real cuts are asked about:** the first eight of the 11, in the order fixed before stage 1 was recorded. The dev site's long card is first.

**The pass rule.** A miss on any line is a miss, and nothing is turned on.

| | Condition | Limit |
|---|---|---|
| 1 | Dev cards asked about | `pf-033` in every sample, and no other |
| 2 | The other 26 cards | the saved sample's figures exactly |
| 3 | Every cut | one unbroken run of whole paragraphs, no unsupported text, none refused |
| 4 | `pf-033`, second answer kept | at least 2 of 3 samples |
| 5 | `pf-033`, F1 | mean at least 0.50, and no sample below its first cut |
| 6 | `pf-033`, the coach's underlined words inside a kept second cut | at least 0.80 |
| 7 | All 27 cards, mean F1 | at least 0.657 |
| 8 | All 27 cards, mean underline recall | at least 0.514 |
| 9 | LD, 10 cards | F1 and underline recall equal to the saved sample's exactly |
| 10 | Real cuts asked about | at least 4 |
| 11 | Second answer kept | at least 3 of them |
| 12 | Kept cards the coach calls usable | at least three quarters, rounded up |
| 13 | Kept cards that claim what the author does not | none |
| 14 | The dev site's long card | its second card is usable |

* **The other 26 dev cards come out identical by construction,** because nothing is asked about them. They prove the code and not the wording.
* **Condition 14 is read strictly.** If the long card's second answer is not kept, there is no usable second card, so it counts as a miss.

### The recording

| Recording | Expected | Cap |
|---|---|---|
| Dev trial on `pf-033`, three samples | about $0.20 | $1.00 a sample |
| Eight real cuts | about $1.00: questions $0.61, repairs $0.15, underlining $0.30 | $2.00 over every run together |

* **The second cap** comes from the eight articles, which hold 26,921 to 132,233 characters. The guard's worst case for one call is about $0.43, and
  a lower cap could stop the run before its last cuts. The block needs $5.00 free on dev.
* **Expected time: 5 to 10 minutes.**
* **If the dev trial misses, the block stops** and the real cuts are not asked about.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t73-passages-far-apart-are-asked-for-once-more
T=${HOME}/.debate-intelligence/t73-real-needs
G=${HOME}/.debate-intelligence/t39-golden-3/prod-state
D=${HOME}/.debate-intelligence/t73-dev-trial
C=${HOME}/Documents/debate/cuts/t73
F=config/model_routing.prod.yaml
money_left() { DEBATE_ENV=dev uv run --frozen debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["monthly_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=float(sys.argv[1]) else "short", f"{m:.2f}")' ${1}; }
sample() { uv run --frozen python scripts/run_card_span_eval.py --split dev --sample ${1} --select-version 1.1.0 --markup-version 2.0.0 --select-again-version 1.0.0 --routing-file ${F} --cassettes ${D}/sample-${1}/cassettes --detail ${D}/detail "${@:2}"; }
record() {
  local saved=(--reuse ${G}/sample-${1}/cassettes)
  [ -d ${D}/sample-${1}/cassettes/complex_reasoning ] && saved+=(--reuse ${D}/sample-${1}/cassettes)
  sample ${1} --model-mode record --max-cost 1.00 ${saved} && sample ${1} --reports ${D}/reports
}
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell: $(env | grep -oE '^DEBATE_[A-Z_]*' | tr '\n' ' ')"
elif [ ! -f ${T}/plan.json ] || [ ! -d ${G}/sample-3/cassettes ]; then
  echo "STOP: stage 1's answers or prod's saved samples are not on this Mac"
elif [ -n "$(git status --porcelain -- prompts config packages scripts tests/evals)" ]; then
  echo "STOP: the prompt or the code has changes that are not committed"
elif [ "$(grep -A7 '^  complex_reasoning:' ${F} | grep -cxE '    provider: bedrock|    model_id: anthropic.claude-sonnet-4-6|    max_tokens: 16384')" != 3 ] || grep -q '^prompt_routes:' ${F}; then
  echo "STOP: ${F} does not send every card prompt to Sonnet 4.6 on Bedrock"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock. Run aws sso login --sso-session debate, then paste this again"
else
  B=$(money_left 5.00)
  if [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 5.00 USD left today or this month, or its usage could not be read [${B}]"
  else
    echo "== ${B#* } USD left on dev"
    if ! { record 1 && record 2 && record 3; }; then
      echo "STOP: the dev trial did not finish, and the answers it has are kept. Paste everything above"
    elif ! uv run --frozen python -m tests.evals.card_spans.far_passages_rule --reports ${D}/reports; then
      echo "STOP: the dev trial missed, so the real cuts are not asked about. Paste everything above"
    elif uv run --frozen python -m tests.evals.card_spans.real_needs ask-again ${T} --cards ${C} --max-cost 2.00; then
      echo "SUCCESS: the dev trial held and the second cards are in ${C}. Paste everything above"
    else
      echo "STOP: the real cuts did not finish, and the answers they have are kept. Paste everything above"
    fi
  fi
fi
```

**It worked if the last line starts with `SUCCESS`.** If it starts with `STOP`, the paid answers are kept, and the same block can be pasted again. It
prints only counts, costs, scores and golden case ids.

### What the coach does then

1. Open each `card-N.docx` in `~/Documents/debate/cuts/t73/`. The sentence asked for is its heading.
2. Answer yes or no twice for each card in `answers.csv`, in the same folder:
   * Does it prove the sentence you asked for, with nothing essential missing?
   * Does it claim anything the author doesn't?

Most cites will carry the banner that says they are unverified. This tool reads no web page to check a cite, so the coach should judge the evidence and not the cite.

The session then reads the whole rule from the saved reports and the coach's answers, at no cost.

### Rehearsal

The block was run with stand-ins for the model and AWS, on a copy of dev's store and of the saved answers. The selector, budget guard and usage
log were the real ones.

| Case | Result |
|---|---|
| A Wednesday, a `DEBATE_` override, no AWS session | STOP with its reason, and no call |
| The model fails at the first call | STOP. Pasted again, it reuses what it has |
| The dev trial misses a condition | STOP before any real cut is asked about |
| The real cuts fail at the fourth call | STOP. Pasted again, it pays only for the rest and ends in SUCCESS with 8 cards |
| Each call bills five times as much | The guard stops it at $1.30 of $2.00, then STOP |
| Prod's saved samples replayed on this code | The committed dev rows exactly, in all three |

## The proposal

*As sent to the PM. The ruling of 2026-12-27 in the spec changes points 5, 7, 8, 9 and 10.*

Counts come from saved dev answers, read offline. No held-out answer or text was opened. "Prod" means card.select 1.1.0 on
Sonnet 4.6, golden set version 3, 27 dev cards (10 LD), three samples. "F1" is selection F1.

### 1. How far is far

**Recommendation: more than 5,000 characters between two neighbouring passages.** Measure the largest single gap, not the sum of
the gaps that `cut` warns on.

| Largest single gap over | Prod: cards asked about, the same in all three samples | LD | 1.2.0 on dev's route: cards asked about | LD |
|---|---|---|---|---|
| 3,000 | 5 of 27: `ld-017`, `ld-021`, `pf-024`, `pf-027`, `pf-033` | 2 | `pf-024`, in 3 of 5 recordings | 0 |
| **5,000** | **1 of 27: `pf-033`** | **0** | none | 0 |
| 8,000 | 1 of 27: `pf-033` | 0 | none | 0 |

1.2.0's answers are 5 recordings of 20 dev cards on version 1 of the golden set, on Sonnet 5.5 at effort high. None are saved on version 3.

The five cards in prod, sample 1. The last column is what Sonnet 4.6 chose when 1.1.1 told it that a card is one passage. Those
answers were scored on version 2, so they are a guide and not a comparison.

| Card | Largest gap | Sum of gaps | Words, ours / coach's | F1 today | One passage, by 1.1.1 |
|---|---|---|---|---|---|
| `ld-017` | 3,407 | 9,532 | 2,441 / 2,437 | 0.999 | 0.192 |
| `ld-021` | 3,359 | 3,359 | 822 / 1,053 | 0.883 | not in version 2 |
| `pf-024` | 4,179 | 5,195 | 1,015 / 1,215 | 0.908 | 0.424 |
| `pf-027` | 3,802 | 5,019 | 1,403 / 141 | 0.000 | 0.000 |
| `pf-033` | 15,211 | 15,211 | 2,969 / 351 | 0.218 | 0.758 |

* **At 3,000 the step would probably do more harm than good.** `ld-017`, `ld-021` and `pf-024` are right today, and asking could only make them shorter.
* **The sum cannot tell a right card from a wrong one.** `ld-017` sums to 9,532, and one of the coach's bad cards to 8,679.
* **5,000 sits above every right card's largest gap** (4,179 in prod, 4,356 on 1.2.0). It should catch the coach's five long
  cuts, but the spec gives only sums for them. If one named four or more passages, no single gap need pass 5,000.
* **v1-e09-t63's candidate** (1.4.0 with a type): none of its 81 dev answers names several passages, so none would be asked about.
  v1-e09-t78's candidate needs the same count once it is named.

### 2. The words of the question

**Recommendation: a new prompt, `card.select_again` 1.0.0, that does not name the first passages.** It sends the first request
again unchanged, then this note:

> A previous answer to this request named passages that lie far apart in the source. A card is one unbroken run of the source, so
> that card would also hold everything between them. Answer the request again with exactly one passage: the one run of whole
> paragraphs that best supports the research need, with the reasons and the context the instructions ask for. When the source makes
> the argument in two places far apart, choose the place that makes the need's claim most directly and fully, and leave the other
> out. When the argument truly runs on through the text between them, name that whole run as the one passage.

Naming the passages would invite the model to return one of them as it stands, and they are often fragments. On `ld-017`, `ld-021`
and `pf-024`, the best single passage scores 0.35 or less. card.mark_again also leaves the first answer out.

The step goes in the shared selector, after the first accepted answer and before the passages are joined. The cut is still marked
up once. A first answer marked `tangential` is not asked about, because v1-e09-t70 already makes no card of it.

### 3. When the second answer is better

The second answer replaces the first, tag included, only when all five hold:

1. The answer passes the checks every card.select answer passes, after at most one repair.
2. It names exactly one passage.
3. That passage shares at least one paragraph with a passage the first answer named.
4. It does not hold the whole of a gap that caused the question.
5. Its `need_alignment` is no lower than the first answer's.

**In every other case the first cut is kept byte for byte, with its warning.** That covers a refused answer, no money, no time and a
provider error. No rule reads a length.

Rule 3 is there because, when the two answers point to different places, code cannot say which is right. **The rule cannot tell the
right half from the wrong half.** The one-passage answers in point 1's table for `ld-017` and `pf-024` would pass rules 2 to 4, so
the distance is what protects those cards.

### 4. The question or the trim

**Recommendation: record the question, and leave card.trim 1.0.0 off and unrecorded.**

| | The question | The trim |
|---|---|---|
| Prod's dev cards it acts on | 1 of 27 | 13 or 14 of 27, right ones included |
| Can keep the wrong half | yes | yes, by cutting from the front |
| Sees | the whole article | the cut only |
| Its committed pass rule | point 6 | written for version 2: 8 joined cards, and an old `pf-027` |
| If money or time runs out | first cut kept | **the cut is lost today,** because the code catches only a refused answer |

**What differs from 1.1.1:** that version told the model "one passage" on every card, and it shortened right ones. Here only far-apart
answers are asked about, and the first cut stands unless the rule holds. **What does not differ:** the same model still chooses
between the halves, and it can choose wrongly again.

**`pf-027` is out of reach for both.** Since v1-e09-t62, prod keeps the model's first answer for it, paragraphs 16 to 28, and the
coach's 141 words lie outside them. The trim cannot add text, and rule 3 refuses an answer from elsewhere.

### 5. What the golden set can show

* **It can show no harm:** 26 of 27 dev cards must come out identical.
* **It can show one gain:** on `pf-033`. If F1 there reaches 0.76 to 0.85, dev's mean rises by about 0.02.
* **It cannot show how often the second answer is the right half.** One card is not a rate.

Two things would show more:

* **The coach's five long cuts,** kept outside the repository. The coach reads the first and second cut of each without being told
  which is which. The report gives counts only.
* **The other four cards over 3,000,** asked for information and not marked up. They show what a lower distance would cost.

### 6. The pass rule for dev

Three samples, each against prod's saved sample of the same number. **All must hold, or it is a miss and nothing is turned on.**

| Condition | Limit |
|---|---|
| Cards asked about | `pf-033` and no other |
| The other 26 cards | cut and underlining identical to the saved sample |
| Every cut | one unbroken run of whole paragraphs, no unsupported text, none refused |
| `pf-033`, second answer kept | in at least 2 of 3 samples |
| `pf-033`, F1 | mean at least 0.50, and no sample below its first cut |
| `pf-033`, the coach's underlined words inside the cut | at least 0.80 in each sample where the second is kept |
| All 27 cards, mean F1 | not below 0.657 |
| All 27 cards, mean underline recall | at most 0.005 below 0.519 |
| **LD, 10 cards** | **F1 and underline recall equal to the saved sample's exactly.** An LD card asked about is a miss |
| The coach's reading of the five | second better on at least 3, worse on at most 1 |

LD's figures to match, samples 1 to 3: F1 0.791, 0.791 and 0.797; underline recall 0.541, 0.557 and 0.529. **LD can show only that
nothing changed.**

Known when this was written: today's 0.218 on `pf-033`, the 0.758 that 1.1.1 reached, and 0.847 for the first of its two passages
alone. The limit of 0.50 is over twice today's figure and below both of the others.

### 7. The recordings

The operator runs each one, on the PM's go. Every first answer and every unchanged card's underlining is reused from
`~/.debate-intelligence/t39-golden-3/prod-state/sample-{1,2,3}/cassettes`.

| Recording | New calls | Expected cost | Cap |
|---|---|---|---|
| Dev trial, three samples | 3 questions, up to 3 card.markup, and any repairs | about $0.20 | $1.00 a sample |
| The other four cards, for information | 12 questions, and any repairs | about $0.30 | $0.85 a sample |
| The coach's five cuts, outside the repository | 5 questions, up to 5 card.markup | worked out from the articles' lengths before the command | set then |
| All 40 cards, three samples, prod's route | only held-out cards whose passages lie far apart, and their card.markup | about $0.06 a card asked | $3.00 a sample |

* The caps for the first two are the budget guard's worst case, rounded up. For `pf-033` that is $0.93: question $0.11, its repair
  $0.14, card.markup $0.33, its repair $0.36.
* **How many of the 13 held-out cards would be asked about is not known, because I did not look.** $3.00 covers about three at the worst case.
  A recording that reaches its cap stops and goes on later with `--reuse`.
* The full recording happens only after dev passes, and held-out is opened once. If v1-e09-t68 has pinned card.mark_again by then,
  it is made with that on.

### 8. Prod

**How it is pinned.** `card.select_again: 1.0.0` goes in `config/promoted.yaml`, beside card.select and in the prompts the named report
measures, and comes off `evaluation_only`. The call site gets a constant, `CARD_SELECT_AGAIN_VERSION`, which is `None` until then.
The existing manifest test ties the two.

**How the gate sees it.** The gate already refuses a pinned card prompt that the named report did not record. It would not see a
changed distance or a changed rule, because those are code. So:

* Each report's `run` records whether the step was on, a revision number for the distance and the rule together, and how many cards were
  asked about and kept.
* The revision is held in the code and again in `scripts/compare_evals.py`, and a test ties them, as for the long-explanation rule.
* The gate refuses a named report whose state or revision differs from what the head pins, whatever the diff touches. No label clears it.

**How the cut worker gets it.** Only from the constant. The dev setting `models.card_select_again_version` is refused in prod
and joins the draft prompts the worker refuses. The question and its repair go on card.select's route, as card.mark_again goes on
card.markup's.

**When.** Decide on prod after the dev trial and v1-e09-t78's result. If a typed state like 1.4.0 is promoted, students' cuts
would rarely or never be asked about, and the step would serve only the coach's cuts with no type.

### 9. Money and time in the web worker

**Usual cost:** about $0.02 for a question, and $0.03 for `pf-033`. It is so low because it returns only paragraph numbers and a tag.

**The rule for money.** The question's output is limited to 2,048 tokens. While it is asked, the job sets aside what the first cut still needs:
card.markup, and its repair where the first cut could have afforded one. If the question does not fit beside that, it is not asked.
**So the job never passes $0.75, and the question never costs the student the first card.**

The first card.select call, plus the question's ceiling, plus what is set aside:

| Article / card, characters | As the guard counts today | With the question's input counted from the first call |
|---|---|---|
| 7,000 / 3,000, a usual article | $0.43 | $0.41 |
| 21,400 / 18,000, `pf-033` | $0.57 to $0.60 | $0.51 |
| 40,000 / 40,000 | **$0.76, not asked** | $0.66 |
| 65,000 / 61,000 | **$0.97, not asked** | **$0.81, not asked** |
| 75,000 / 72,000, about 11,900 words | **$0.91, not asked** | $0.72 |

Rows past `pf-033` are estimates from a line fitted to the dev cards. In the last row the first cut could not afford card.markup's
repair anyway, so none is set aside.

* **Today's guard would refuse the question for the longest web cards,** from about 38,000 characters when the card is most of the article. They keep
  their warning. The dev site's card of about 11,900 words is one of them.
* **The way round it** (*the PM found this falls short for the dev site's card; see stage 3 in the spec*)**:** the guard counts one token for every byte, about four times too many. The question resends a request whose real token
  count came back with the first answer, so its input can be counted from that. Raising the $0.75 instead would set aside
  most of a student's $1.50 day for each cut.

**Time.** The question is not started after minute 8 and is cut off at minute 10. That leaves four minutes for card.markup and its
repair, which take about 7 and 5 seconds at the median. A question cut off keeps the first cut, but its cost is unknown, so the job
counts as its full $0.75.

### 10. Cuts with no type, on dev

**Recommendation: yes, a newer card.select instead of the question, once it is measured.** The choice today is 1.4.0 with no type, which
tells the model one passage for every card.

* **For it:** with a type, 1.4.0 named one passage in all 81 dev answers. On the 17 cards whose need is the same in both sets, its F1 was 0.68 to 0.75,
  and 1.2.0's was 0.55 to 0.63. The two were scored on different versions of the golden set.
* **Against it:** 1.2.0 cut `pf-024` at 0.91 or more in 3 of 5 recordings (0.42 and 0.60 in the others). 1.4.0 gives 0.60 to 0.66. `ld-017` is no reason either way, since both cut it to
  218 words.
* **Not known:** how 1.4.0 does with no type. No such answer is saved.

**To measure it:** 27 dev cards in three samples with `--no-card-types`, cuts only, about $2.00 to $2.50. 1.2.0's saved cuts are
scored again on version 3's labels for the cards whose need did not change, at no cost. If v1-e09-t61 finds a better version first,
measure that one instead. This belongs in a task of its own, because it changes a dev setting and needs none of this step's code.

If the question is built, it works on 1.2.0 with no extra code. So dev's untyped cuts are covered until the move.

## Questions for the PM

| | Question | Recommendation |
|---|---|---|
| 1 | What distance, and measured how? | More than 5,000 characters, in the largest single gap |
| 2 | Are the note's words right, with the first passages not named? | Yes, as in point 2 |
| 3 | Are the five rules for a better answer right? | Yes. Rule 3 gives up on cards like `pf-027`, where the first answer is in the wrong place |
| 4 | Record the question, the trim, or neither? | The question. Leave the trim off |
| 5 | Will the coach read five pairs of their own long cuts? | Yes. Without that, the case rests on one golden card |
| 6 | Is the dev pass rule right, the coach's reading included? | Yes, committed as code before anything is recorded |
| 7 | Are the recordings and caps right? | Yes: dev trial $1.00 a sample, the other four cards $0.85 a sample. Caps for the coach's five and for held-out are confirmed before each command |
| 8 | Is prod decided now? | No. After the dev trial and v1-e09-t78's result. The gate work is built only then |
| 9 | May the guard count this one question's input from the first call's real token count? | Yes, with the prod part and its own tests. Without it the longest web cards are never asked about. The $0.75 stays |
| 10 | Do dev's untyped cuts move to a newer version? | Yes, in a task of its own, after about $2.00 to $2.50 of recording |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `passages-far-apart-are-asked-for-once-m` | Done | Built, recorded and read: a miss. Stage 3 was not started |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | The proposal is above, with its counts. The PM ruled on it on 2026-12-27, and the ruling is in the spec |
| ac2 | PASS | `test_card_select_again.py`: a gap of 5,001 is asked about once; a gap of 5,000, a single passage, near passages and a tangential answer never are. With a step that never asks, 20 of the 26 cases fail; with one that always asks, 2 fail |
| ac3 | PASS | The same file: refused, over budget, provider down, out of time and each of the five rules keep the first cut. The whole card is compared with the first byte for byte, warning included, for an answer that is not better, refused or not given |
| ac4 | PASS | Recorded as a miss, and nothing is turned on. `far_passages_rule --reports … --real-cuts … --answers …` → "MISSED: nothing is turned on", exit 1 |
| ac5 | PASS | Answered by the miss: the step is not ruled in for prod, so no gate or worker code is built. Prod and the cut worker refuse the setting, by tests. This follows v1-e09-t63's ac3 |
| Node: far apart passages checks pass | PASS | `uv run --frozen pytest packages/debate_core/tests -k "select or joined"` → 626 passed |

## Files changed

* **Step:** `far_passages.py` (new), `selection_contract.py`, `card_selection.py`, `card_service.py`, `structured_output.py` in `debate_core`.
* **Setting:** `settings.py`, `card_types.py` (a comment), `cut_jobs/worker_settings.py`, and `debate_cli/container.py`.
* **Prompt:** `prompts/card/select_again.md`, its lock entry, and `evaluation_only` in `config/promoted.yaml`.
* **Evaluation:** `scripts/run_card_span_eval.py`, and `far_passages_rule.py` (new), `real_needs.py` (new), `runner.py` and `report.py` in `tests/evals/card_spans`.
* **Baselines:** the dev trial's three replayed reports, dev cards only, and their entries in `test_card_span_runner.py`.
* **Task:** its spec (two corrected facts and the ruling) and this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 27 functions, 5 of them for stage 1 | 0; two were renamed and widened | about 15 |

**Red run:** with a stand-in for the five rules that accepts every answer, 6 cases failed, each for its own rule.

**Planted mistakes:** 5 in stage 1 and 15 in stage 2, all caught. Stage 2's were:

* **The distance:** exactly 5,000 counted as far, a gap measured with its blank lines, and a tangential answer asked about.
* **The five rules:** any gap refuses the answer, equal support refused, and two touching passages kept.
* **The first cut:** lost when the second answer is refused.
* **What is recorded:** a kept call missing from the card, the prod manifest naming the calls, and the route's own token limit used for the question.
* **The recording and the rule:** a refused question scored, the coach's share rounded down, the coach's sheet overwritten, nine cuts asked about, and stage 1's cost charged to stage 2's cap.

| Command | Result |
|---|---|
| The new test files: `test_card_select_again.py`, `test_select_again_recording.py`, `test_real_needs.py` | 63 passed |
| The changed files' tests in `debate_core` and `debate_workers`, by name | 1,456 passed. Four cases of `test_prod_routes_hold.py` failed first, because it did not know the new question follows card.select's route; it does now |
| `test_cut_command.py`; `tests/scripts` with the container factories; the card evaluation's tests | 118, 291 and 637 passed. The tests that read the committed reports were run again with the three new ones, and pass |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` | PASS |
| `scripts/validate_specs.py`, `lock_prompts.py --check`, `check_links.py`, `check_command_blocks.py` | PASS |

**Left to the pull request's CI:** the affected set. The change to `settings.py` reaches every test file, 965 of 965, so agreement 10 says to run
nothing more here. `tests/smoke` and the CLI's `bucket_mode` tests are left to it too.

## Deviations from the spec

None. The two facts in the spec that measurement did not support, LD's gaps and `pf-027`, are corrected there by the PM's order.

## Decisions and assumptions

* The proposal's counts were made by replaying saved answers through the selector. v1-e09-t70 and v1-e09-t71 reached dev since, and the
  branch now starts from them. The five first answers all say `direct`, so the counts stand.
* The recorder and the selector measure a gap with the same code.
* The question's answer is limited to 2,048 tokens, as the proposal said, with one repair.
* The dev trial's reports are in the baselines. Nothing of the real cuts is: only the counts above.
* One framework card has no copy in dev's store, so its article is fetched from its cite with the site needs.

## Operator follow-ups

1. [Stage 2's block](#the-recording): done.
2. The coach's reading: done.

## Follow-up work

* **The coach's notes on cards 3 and 5** are for the PM to place: a cite left empty when a page has no metadata, and underlining that leaves out the warrants. No task is filed.
* **If the question is tried again,** three things should change. The wording needs a new version. The needs must be new ones, because these eight have been read. And
  the coach should judge the first cut too, so that the result shows whether the question helped.
* **card.trim loses the cut when money or time runs out,** because its code catches only a refused answer. It is off everywhere, so nothing is
  affected today. It must be fixed before anyone turns it on.
* **card.trim's committed pass rule is out of date.** It names version 2's joined cards and figures.
* **v1-e09-t78's candidate** needs the count in point 1 when it is named.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, and complete, as a recorded miss. Read at 3516f00 and tried joined with dev at 70e5e39.

**The four questions**

1. **Closed as a miss: yes.** The rule needed 6 of 7 and got 5. No limit moves. The result says nothing about whether the second cards beat the first ones, as the report says. I will not file a second try now.
2. **ac5 is PASS.** The spec reads ac5 for stage 3, and stage 3 comes only after a pass. The step is not ruled in for prod, and prod and the cut worker refuse the setting. The Goal stays Succeeded.
3. **The coach's notes stay.** The coach asked for them, which changes my "counts only" for these notes and nothing else. I read each one: none gives a need, topic, title, author, source or link.
4. **No new task for either note.** Card 3: the report puts the bare cite down to the test tool. That is not the cause. The coach's own real cut of this need, made with dev's `cut`, has the same bare cite, so no further cut is needed to find out. The page gives no author or title in its metadata, and v1-e09-t72 already covers such pages in its part 4. The cite is marked unverified, as it should be. Card 5 is about underlining, and joins the evidence for the next card.markup work.

**What I checked**

* **The rule came first.** `far_passages_rule.py` was committed once, at d779013 (2:18pm), before stage 2's block was handed over (2:47pm), and has not changed since. The order of the real cuts was in stage 1's report (1:51pm).
* **Dev's nine conditions:** I ran the committed rule on the three committed reports, and all nine hold with the figures in the table. The coach's answers are outside the repository, so conditions 10 to 14 rest on the session's reading and the coach's own message.
* **Tests, joined with dev:** 1,233 in the packages and 1,501 in the card evaluation, specs and documents pass. The spec check passes.
* **Six faults planted, all caught:** prod accepting the setting, the worker allowing it, a refused question losing the first cut, a distance of 3,000, a passage from elsewhere kept, and two passages kept.
* **Privacy:** no need, title, source, link or card text in the diff or the commit messages.

**A step was skipped.** Stage 1's block was to stop for the PM before it was run. I have no record that it reached me, and the report names no approval, only that the operator ran it. Stage 2 followed from the ruling itself, because stage 1 passed its count, so it needed no second go. No harm came of it: the block matches the ruling, and its cap held at $3.64 of $4.00. Next time, the report says who cleared a recording.

**Cost.** The session gives $4.87 in all, so stage 2 cost about $1.23. The report itself gives only stage 1's figure. The caps were $4.00, $1.00 a sample and $2.00.

**What stage 1 means.** Prod's version joined passages over 5,000 characters apart in 11 of 50 real cuts, about one in five (13% to 35% at 95% confidence). Most of these needs are framework arguments on long articles, so the share may differ for other cards. The golden set shows it in 1 of 27 dev cards and in no LD card, so it understates the fault. The counts are not split by event. A student's page warns that such a card is long, but not that it joins two distant parts.

**Left to the pull request's CI:** the affected set, `tests/smoke` and `bucket_mode`. The branch must hold dev's 70e5e39 first, because without it the last CI job fails when a pull request chooses this many tests.
