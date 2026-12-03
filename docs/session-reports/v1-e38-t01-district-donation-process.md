# Session report: v1-e38-t01-district-donation-process

| | |
|---|---|
| Task | `v1-e38-t01-district-donation-process` — District donation process |
| Spec | [`plan_specs/v1/e38-donations/t01-district-donation-process.yaml`](../../plan_specs/v1/e38-donations/t01-district-donation-process.yaml) |
| Epic / release | `v1-e38-donations` / `v1.6` |
| Branch | `task/v1-e38-t01-district-donation-process` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

This session did the first plan node and stopped, as the PM's context of 2026-11-13 asked:
it wrote the question list for the district business office and the activities director, and
[`docs/policies/donations.md`](../policies/donations.md) as a version 0.1 draft skeleton. It also
drafted the email for Charlie to send. The skeleton follows caselist-data-use.md: a status table,
the "not legal or tax advice" statement near the top, Scope, the fourteen questions, an empty
confirmation register, and empty District process, Receipts and tax acknowledgments, Required
wording and Restrictions sections. **No payment URL, payee or wording is recorded**, because the
district has confirmed nothing yet. The other three nodes wait on the district's written reply and
on Charlie's approval, so **the task Goal stays `InProgress`** and ac1 to ac6 are NOT RUN. The PM
should look first at the [email to send](#email-to-send) and at the
[question list](#question-list-for-the-district).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `questions-and-skeleton` | Done | Question list and policy skeleton committed (`0919fd0`) |
| `district-conversation` | Not started | Waits on Charlie sending the email and the district's written reply |
| `policy-sections` | Not started | Depends on `district-conversation` |
| `approval` | Not started | Depends on `policy-sections`; needs Charlie's approval |

## Question list for the district

These are the questions in the policy's
[Questions for the district](../policies/donations.md#questions-for-the-district) section, with
the same numbers the confirmation register uses.

| # | Short name | Question |
|---|---|---|
| 1 | Online giving | Is there an online payment portal for gifts to the debate team's activity account? The exact link; whether it goes straight to the account or the donor picks it from a list, and under what name |
| 2 | Giving by check | The exact payee, the memo line that designates the debate account, and where to mail or drop off a check |
| 3 | Account name | How the district wants the activity account named on the website |
| 4 | Other methods | Whether online or check is preferred, and whether any other method is accepted or should not be offered |
| 5 | Receipts | Who issues receipts and tax acknowledgments, whether they are automatic, and how a donor asks for one |
| 6 | Tax wording | What, if anything, the site may say about tax treatment: the district's exact words, or say nothing and refer donors to the business office |
| 7 | Required or prohibited wording | Wording a donation page must include, and wording it must not use |
| 8 | Gifts for one student | Whether a gift may be earmarked for an individual student, or must go to the team as a whole |
| 9 | Gift-acceptance thresholds | Whether a gift above some amount needs approval or a gift-acceptance form, and who approves it |
| 10 | In-kind gifts | Whether gifts of goods or services are accepted, and through whom |
| 11 | Employer matching | Whether employer matching gifts are accepted, and what a donor's employer should be told or whom to contact |
| 12 | Booster group | How gifts to the district account relate to any parent booster group; whether the site should mention one |
| 13 | Thanking donors publicly | Any district rule about naming or thanking donors publicly |
| 14 | Changes | Who tells the team if the portal link, payee or required wording changes |

Questions 1 to 12 are the spec's list. Questions 13 and 14 are added; see
[Decisions and assumptions](#decisions-and-assumptions).

## Email to send

Written for: the district business office and the activities director, sent by Charlie from his
own account.

**Recommendation: one email addressed to both.** The questions overlap: the booster
relationship, required wording and thanking donors could belong to either office. One thread
lets each answer their own part, shows each what the other said, so they cannot contradict each
other unnoticed, and gives Charlie one dated written record to keep. If Charlie would rather send
two, questions 1 to 6, 9, 10, 11 and 14 go to the business office, and 7, 8, 12 and 13 to the
activities director, each email keeping the numbering below.

The email contains no student's name, no team member's name and no money figures. The bracketed
parts are for Charlie to fill in.

```text
Subject: Debate team donations: questions about gifts to the activity account

Hi [business office contact] and [activities director],

The debate team's website (wfbdebate.org) will soon have a page where parents and
supporters can give to the team's activity account. The site will only link to the
district's own payment method, or give check instructions. It will never take payments,
card details or donor information itself, and it will say nothing about receipts or taxes
beyond what you tell us.

So that the page says exactly what the district wants, could you answer the questions
below in writing? A reply to this email is perfect. Some are probably for the business
office and some for the activities office, so please answer whichever are yours. "Not sure"
or "ask someone else" is a fine answer.

Giving
1. Is there an online payment portal for gifts to the debate team's activity account? If
   so, what is the exact link we should use? Does it go straight to the debate account, or
   does the donor choose it from a list, and under what name?
2. For a gift by check: who should it be made out to, what should go on the memo line, and
   where should it be mailed or dropped off?
3. How should we name the team's activity account on the page?
4. Do you prefer online or check? Is any other way of giving accepted, or one we should not
   offer?

Receipts and taxes
5. Who issues receipts and tax acknowledgments? Does a donor get one automatically, and if
   not, how do they ask for one?
6. What, if anything, may the page say about whether a gift is tax-deductible? We would use
   your exact wording, or say nothing and point donors to the business office.

Wording
7. Is there wording the page must include, or wording it must not use?

Limits
8. Can a gift be set aside for one particular student (for example, that student's fees or
   travel), or must gifts go to the team as a whole?
9. Does a gift above a certain amount need approval or a gift-acceptance form?
10. Do you accept gifts of goods or services (supplies, food, travel, judging), and through
    whom?
11. Do you accept employer matching gifts? If so, what should a donor tell their employer,
    or whom should they contact?
12. How do gifts to the district account relate to a parent booster group? Should the page
    mention one, or keep the two separate?

Other
13. Is there a district rule about thanking donors publicly by name? We would only list a
    donor with their written permission.
14. If the payment link, payee or wording changes later, who will let us know?

If it is easier to talk, I am glad to meet, but I would still be grateful for a short
written reply afterward so I have the answers on file.

Thank you,
[Your name]
[Your title]
```

When the replies come back, Charlie keeps them outside the repository. The resumed session needs,
for each answer: the answer as written (the payment link, payee and memo line copied exactly),
the role of the person who answered, the date and the channel (email, letter, meeting with a
written follow-up). It does not need anyone's email address or any account number, and these
should not be pasted into the session.

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — answers recorded with role, date and channel; written confirmation kept outside the repository | NOT RUN | Needs the district's written reply. The register exists with every row "Open: not yet answered", and its introduction says Charlie keeps the written confirmation outside the repository |
| ac2 — District process gives the approved payment method exactly as confirmed | NOT RUN | Needs the district's written reply (questions 1 to 4). The section says nothing is recorded until confirmed |
| ac3 — Receipts and tax acknowledgments section; "not legal or tax advice" near the top | NOT RUN | The statement is in the opening paragraphs (line 18); the receipts section waits on questions 5 and 6 |
| ac4 — Required wording, Restrictions and Platform boundaries sections | NOT RUN | Waits on questions 6 to 12; Platform boundaries is written in the `policy-sections` node |
| ac5 — Donor recognition rules | NOT RUN | Written in the `policy-sections` node, after question 13 is answered |
| ac6 — Charlie's approval recorded, linked from docs/README.md, change control | NOT RUN | `approval` node: needs Charlie's sign-off. The link from docs/README.md comes from the refresh workflow after merge |
| `questions-and-skeleton`: Policy skeleton states it is not legal or tax advice | PASS | `grep -n "not legal or tax advice" docs/policies/donations.md` → `18:**It is not legal or tax advice.** ...` |
| `district-conversation`: District process section present | NOT RUN | `grep -n "^## District process" docs/policies/donations.md` → line 122 already matches, because the PM asked for an empty section per answer. The heading of an empty section is not evidence; judge the node by its custom criterion |
| `district-conversation`: District confirmation recorded | NOT RUN | Needs Charlie and the district's written reply |
| `policy-sections`: Receipts, Platform boundaries, Donor recognition sections present | NOT RUN | The Receipts heading exists, empty, in the skeleton. Platform boundaries and Donor recognition are not written yet, so those two checks fail today, as they should |
| `approval`: Policy linked from docs index; Approval section present | NOT RUN | No Approval section yet. docs/README.md is not edited in a task |
| `approval`: Charlie approves the donations policy | NOT RUN | Needs Charlie's approval |

## Checks run

| Command | Result |
|---|---|
| `uv run scripts/check_links.py` | `OK: 3844 relative links and anchors in 663 Markdown files` |
| `uv run scripts/check_command_blocks.py` | `OK: no # comments in 703 shell code blocks in 258 Markdown files` |
| `uv run scripts/docs_index.py --check-descriptions` | `All 72 indexed documents under docs/ have a description` |

The final checks before commit are in [Final checks](#final-checks).

## Files changed

- `docs/policies/donations.md`: new, the version 0.1 draft skeleton and the question list.
- `docs/session-reports/v1-e38-t01-district-donation-process.md`: this report.

## Deviations from the spec

None. Stopping after the first node is the PM's instruction of 2026-11-13, not a scope change.

## Decisions and assumptions

- **Two questions beyond the spec's list.** Question 13 (a district rule on thanking donors) is
  asked because the Donor recognition section (ac5) sets public-facing rules and the district may
  have one. Question 14 (who tells the team of a change) is asked because ac6 makes a new payment
  URL a version bump, and the team can only make one if it hears of the change.
- **Roles, not names, in the register.** ac1 asks for the role of each person consulted, so the
  register has an "Answered by (role)" column. The website publishing policy names the activities
  director; this policy does not need to, and the email leaves both names for Charlie to fill in.
- **Platform boundaries and Donor recognition are not in the skeleton.** They are the team's own
  rules, not district answers, and belong to the `policy-sections` node. Leaving them out keeps
  that node's two section checks failing until the sections are written.
- **Booster fundraising is out of scope** in the skeleton, as the spec says, unless the answer to
  question 12 brings it in.

## Operator follow-ups

Nothing to run.

**Coach action:** send the [email](#email-to-send) to the district business office and the
activities director, and keep the replies outside the repository. When they come back, resume this
task (`scripts/task resume`) and give the session each answer with the role, date and channel.

## Follow-up work

- [`docs/policies/website-publishing.md`](../policies/website-publishing.md) describes
  `docs/policies/donations.md` as "not yet written" in its Scope table and its References. It now
  exists as a draft. Correcting it is an edit to an approved policy (a version bump and a
  re-recorded approval), so this session left it alone; it fits best with this task's `approval`
  node, once donations.md is approved. The PM decides.

## Final checks

Run on the final tree, with this report written.

| Command | Result |
|---|---|
| `uv run scripts/validate_specs.py` | `OK: 684 files, 41 epics, 621 tasks, 22 releases` |
| `uv run ruff check` / `uv run ruff format --check` | `All checks passed!` / `2107 files already formatted` |
| `uv run lint-imports` | `Contracts: 20 kept, 0 broken.` |
| pyright | Not run: no Python changed, so there is no changed package to check |
| `uv run scripts/check_command_blocks.py --base origin/dev` | `OK: no # comments in 703 shell code blocks in 260 Markdown files (1 session reports changed since origin/dev)` |
| `uv run scripts/check_links.py` | `OK: 3868 relative links and anchors in 664 Markdown files` |
| `.venv/bin/python scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run` | **Stopped at its 115-second limit, no result.** The selection is 50 of 762 test files, reached through generic edges from the three changed files: the task spec (through `scripts/affected_tests.py` and the CI selection tests, including `test_ci_workflow_test_job.py`, which collects the whole suite several times), this report (through `scripts/task_helper.py`) and the documentation checks. Under the PM's ruling of 2026-10-19 a selection over about two minutes is left to the pull request's CI, with no operator hand-off |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -q tests/docs/test_check_links.py tests/scripts/test_docs_index.py tests/scripts/test_check_command_blocks.py tests/architecture/test_single_interpreter_source.py tests/specs/test_validate_specs.py` | `276 passed in 4.54s`: the tests that read the new policy, this report and the spec |

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-11-13

**Notes:**

Accepted for a partial merge (`scripts/task pr --partial`). The questions-and-skeleton node is done.
The Goal stays `InProgress` for the district's written reply and the coach's approval.

* **The skeleton follows the spec and the house style.** It has the status table, "not legal or tax
  advice" near the top, Scope with booster fundraising out unless question 12 brings it in, and an
  empty confirmation register keyed by role, never by name. No payment URL, payee or wording is
  recorded before the district confirms it.
* **The two added questions (13 and 14) are right.** Each feeds a criterion: ac5's recognition rules,
  and ac6's version bump on a changed URL.
* **One email to both offices is accepted,** for the reasons given: one dated thread and no
  unnoticed contradiction. It carries no student's or team member's name and no money figures, and
  asks for written answers.
* **One question added by the PM, sent in the email as question 15:** "Does the team need any
  approval before the page goes live, for example a fundraising approval form, or a review of the
  page by the district's communications office?" Districts commonly require one, and a page
  published without it would have to come down. The resumed session adds it to the policy's
  question list and to the register, with the district's answer.
* **Follow-up 1, the website publishing policy's "not yet written":** corrected at this task's
  approval node, with that policy's version bump, as the session proposes.

`scripts/task pr --partial`

## Operator records (recorded by the PM, 2026-11-14)

Added by the PM. Nothing above is changed, and this section is not a review.

The coach sent the email on 2026-11-14, shortened by him so as not to overwhelm the district: four
questions, the draft's 1 (the payment portal and its link), 2 (a check's payee, memo line and where
it goes), 5 (receipts and tax acknowledgments) and 13 (thanking donors by name), with an offer to
meet at the high school. The draft's other questions were not asked, so the page takes the cautious
default for each: it says nothing about tax deductibility and points donors to the business office;
gifts go to the team as a whole; it does not mention a booster group. Question 15 (any approval
before the page goes live) was not in the email; the coach will ask it in person. The page does not
go live before it is answered. The resumed session records each answer with the role of the person
who answered and the date, never their name.

## Resumed 2026-12-02: the district's answers recorded, policy version 1.0 awaiting the coach's approval

| | |
|---|---|
| Session status | COMPLETE: both policies approved by the coach on 2026-12-02; Goal `Succeeded` |
| Resumed from | origin/dev at `0b3a357`, worktree recreated by `scripts/task resume` |
| Commits | `4a82249` (donations policy 1.0), `f39cb22` and `368a798` (this report), `ad8e0f6` (website publishing 1.5), `5627302` (both approvals), the Goal's phase, and this report's last update |

### Summary

The district answered on 2026-12-02 (PM, from the coach). This session recorded each answer in
[`docs/policies/donations.md`](../policies/donations.md) with the answerer's role, the date and the
channel, never a name, and wrote every section that was empty: District process, Receipts and tax
acknowledgments, Required wording, Restrictions, Platform boundaries, Donor recognition, Open
questions, Review and change control, and an Approval table. The policy is now **version 1.0,
awaiting the coach's approval**. In short: there is no online account, so there is **no payment
URL** and the page offers checks only, payable to "Whitefish Bay School District" with "Debate" in
the memo line, mailed to the high school's main office. Receipts come only from the district.
Donors are thanked only with written opt-in, in their chosen form, never with an amount. The ten
questions not asked (3, 4, 6 to 12, 14) stay open with the PM's cautious defaults. **The Goal stays
`InProgress`** until the coach approves; ac6 and both custom criteria are NOT RUN.

### Plan nodes

| Node | Status | Notes |
|---|---|---|
| `questions-and-skeleton` | Done (2026-11-12) | Question 15, added by the PM's review, is now in the list |
| `district-conversation` | Written; custom criterion waits for the coach | Register filled from the PM's record of the answers |
| `policy-sections` | Done | All five sections written |
| `approval` | Written; waits for the coach | Open questions, change control and the Approval table are in place; the approval itself is the coach's |

### Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — answers with role, date, channel; written confirmation kept outside the repository; unconfirmed answers open | PASS, pending the coach's check of the register | [Confirmation register](../policies/donations.md#confirmation-register): questions 1, 2, 5 and 13 from the activities director by email, 15 in person, all 2026-12-02; the delivery address and the receipt request routes on rows of their own from the head coach. Its introduction says the coach keeps the reply email outside the repository. Questions 3, 4, 6 to 12 and 14 are "Open: not asked" and in [Open questions](../policies/donations.md#open-questions) |
| ac2 — District process: approved method exactly as confirmed, and the account name | PASS, pending the coach's check | Payee `Whitefish Bay School District`, memo `Debate`, mailing address, "no approved payment URL". The account name is unanswered (question 3); the section gives the PM's default as the team's own description, not as a name the district gave |
| ac3 — Receipts section; "not legal or tax advice" near the top | PASS | `grep -n "not legal or tax advice" docs/policies/donations.md` → line 18 (the opening paragraphs) and the Receipts section |
| ac4 — Required wording, Restrictions, Platform boundaries | PASS | Required wording: payee and memo verbatim, no other district wording (question 7 default). Restrictions: 8 to 12, each marked as the team's default. Platform boundaries: link-out only, nothing to link to today, check instructions only, no form or card field, no donor data stored |
| ac5 — Donor recognition rules | PASS | Six rules: written opt-in, the donor's chosen form, no amounts ever, no student in a display name, withdrawal on request, opaque reference with the opt-in kept outside the platform; the district's answer to 13 quoted as the basis |
| ac6 — the coach's approval recorded; linked from docs/README.md; change control | NOT RUN | Needs the coach's approval. `grep -c "policies/donations.md" docs/README.md` → `1` (the refresh workflow added the row after the partial merge). Change control: a new URL, payee, memo line, address or wording is a version bump plus re-approval, with t02's config in the same pull request |
| `questions-and-skeleton`: not legal or tax advice | PASS | `grep -c "not legal or tax advice" docs/policies/donations.md` → `2` |
| `district-conversation`: District process section present | PASS | `grep -c "## District process" docs/policies/donations.md` → `1`, and the section is filled |
| `district-conversation`: District confirmation recorded (custom) | NOT RUN | The coach confirms the register matches the reply email, and that the email is filed outside the repository: item 1 to 3 of the policy's [Approval](../policies/donations.md#approval) checklist |
| `policy-sections`: Receipts, Platform boundaries, Donor recognition present | PASS | `grep -c` for each heading → `1`, `1`, `1` |
| `approval`: linked from docs index; Approval section present | PASS | `grep -c "policies/donations.md" docs/README.md` → `1`; `grep -c "## Approval" docs/policies/donations.md` → `1` |
| `approval`: the coach approves the policy (custom) | NOT RUN | Waiting for the coach's sign-off |

### Checks run

| Command | Result |
|---|---|
| `uv run scripts/check_links.py` | `OK: 3993 relative links and anchors in 686 Markdown files` |
| `uv run scripts/docs_index.py --check-descriptions` | `All 73 indexed documents under docs/ have a description` |
| `uv run scripts/check_command_blocks.py` | `OK: no # comments in 743 shell code blocks in 263 Markdown files` |
| `uv run scripts/validate_specs.py` | `OK: 692 files, 41 epics, 629 tasks, 22 releases` (warnings only; the two for this spec are its boundary mentions of t02 and t03, which are downstream tasks, not prerequisites) |
| `grep -nP '[^\x00-\x7F]' docs/policies/donations.md` | Only the `§14` in References, carried from version 0.1 |
| `grep -n "@" docs/policies/donations.md` | Nothing: no email address in the policy |

### Deviations from the spec

- **The delivery address and the receipt request routes come from the coach, not from the district
  in writing.** The district's email confirms the payee, the memo line, that the high school accepts
  checks, and that the district gives receipts. The mailing address and the two ways to ask for a
  receipt are the coach's instruction (PM, 2026-12-02). They are not a payment URL or district
  wording, so the forbidden entry does not reach them, but ac2 says "exactly as confirmed": the
  register gives each its own row with "Head coach" as the source, so nothing presents the coach's
  instruction as the district's answer.
- **Question 15 was answered in person, not in writing.** The `district-conversation` custom
  criterion speaks of written answers. The register records the channel as "In person". It is not
  a payment detail or wording; the coach decides at approval whether a written line is wanted.
- **No business-office answer.** The spec names the business office and the activities director as
  the people consulted. Every district answer came from the activities director; the business
  office was not consulted separately. The register records who actually answered.
- **The account name is the PM's default, not the district's.** ac2 asks for the name "as the
  district wants it shown", and the forbidden list bars recording wording the district has not
  confirmed. The policy gives "the debate team's account with the Whitefish Bay School District"
  as the team's plain description, says the page must not present it as an official name, and keeps
  question 3 open.

### Decisions and assumptions

- **Version 1.0, not 0.2.** The header and the Approval table say version 1.0 is written and not
  approved; the standing rule in the Approval section keeps the donate page from publishing
  anything until the table records an approval.
- **No example donor name.** The t03 spec's example "The Nguyen family" is written as "The [family
  name] family", so the policy carries no surname a reader could take for a real donor.
- **No coach email address in the policy.** Withdrawal points at the website publishing policy's
  Removal on request, which holds the address.
- **"The platform never receives a list of donors from the district"** is in Platform boundaries 3.
  It follows from "no donor personal data stored" rather than from any district answer.

### Questions for the PM

Paste-ready for the PM:

```text
v1-e38-t01 (donations policy 1.0, awaiting the coach's approval): three points for you.

1. t02's spec assumes a URL. ac2 and ac3 of v1-e38-t02 require site/config/donations.json to hold
   approvedUrl and approvedHost, and the build to fail when approvedUrl is not in donations.md.
   The district has no online account, so there is no URL. Options: (a) amend t02 so the config
   holds the check instructions (payee, memo line, address) and the build fails when any of them
   is not verbatim in donations.md, with approvedUrl optional and absent today; (b) leave t02
   Pending until the district opens an online account. Recommendation: (a). Parents can give by
   check today, and the same guard protects the payee and address that it would have protected
   for a URL.

2. website-publishing.md Donations 2 and 3 and checklist item 9 speak of "the single destination"
   and "the approved URL". With check instructions only, the donate page links out to nothing.
   Options: (a) a version 1.5 of that policy that reads "the approved payment URL or, where there
   is none, the approved check instructions"; (b) leave the wording, reading "no URL" as "no link
   to check". Recommendation: (a), done with the coach's approval in the same pull request as the
   "not yet written" correction your review of 2026-11-13 assigned to this task's approval node.
   It loosens nothing.

3. The register records the delivery address and the receipt request routes as the head coach's
   instruction, and question 15 as answered in person. Accept, or ask the coach for the district's
   written line on either before approval? Recommendation: accept. None is a payment URL or
   district wording.
```

### Operator follow-ups

Nothing to run.

**Coach action: approve version 1.0 of the donations policy and version 1.5 of the website
publishing policy together**, or say what to change. The session then records both approvals
(name, role, date, version), sets the Goal `Succeeded`, and re-runs the checks and the affected
set.

### Files changed

- `docs/policies/donations.md`: version 1.0, the district's answers and every section.
- `docs/policies/website-publishing.md`: version 1.5, approved 2026-12-02 (PM ruling 2 below).
- `plan_specs/v1/e38-donations/t01-district-donation-process.yaml`: Goal phase `Succeeded`.
- `docs/session-reports/v1-e38-t01-district-donation-process.md`: this section.

### PM rulings of 2026-12-02, and what this session did with them

The PM answered the three questions above the same day.

1. **t02 holds check instructions (option a).** The PM amends `v1-e38-t02` in the next batch. This
   task does not edit t02's spec; the need is under [Follow-up work](#follow-up-work-2026-12-02).
2. **Website publishing policy version 1.5 (option a), in this pull request.** Written in
   `ad8e0f6`: [Donations](../policies/website-publishing.md#donations) 2 and 3 and
   [Pre-publication checklist](../policies/website-publishing.md#pre-publication-checklist) item 9
   now read "the approved payment URL or, where there is none, the approved check instructions";
   Scope and References link `donations.md` instead of calling it "not yet written". The version
   note says it loosens nothing. The header says version 1.4 governs until the Approval table
   records 1.5, so a merge before the coach's approval would not trip that policy's standing rule.
   The site code cites these rules by number only (`git grep website-publishing` over `site/`), and
   no number changed.
3. **Accepted.** The register already records the delivery address and both receipt routes as the
   head coach's instruction of 2026-12-02, and question 15 as answered in person by the activities
   director on 2026-12-02. No change was needed. The deviations above about these stand as
   recorded and are settled by this ruling.

The donations policy's Approval section now says that version 1.0 goes to the coach with website
publishing 1.5, each recorded in its own policy's table.

| Command (after `ad8e0f6`) | Result |
|---|---|
| `uv run scripts/check_links.py` | `OK: 4006 relative links and anchors in 686 Markdown files` |
| `uv run scripts/docs_index.py --check-descriptions` | `All 73 indexed documents under docs/ have a description` |
| `uv run scripts/check_command_blocks.py` | `OK: no # comments in 743 shell code blocks in 263 Markdown files` |

### Follow-up work (2026-12-02)

- **`v1-e38-t02` needs the PM's amendment before it starts** (ruling 1): `site/config/donations.json`
  holds the check instructions: payee `Whitefish Bay School District`, memo line `Debate`, and the
  high school main office's mailing address. The build fails when any of them is not verbatim in
  `docs/policies/donations.md`. `approvedUrl` and `approvedHost` become optional and absent today,
  and keep their guard (verbatim in `donations.md`, host allowlisted) for the day the district
  opens an online account. Its ac2, ac3 and ac4 ("leaving the team site for the district's payment
  page") assume a URL today.
- The earlier follow-up (the website publishing policy's "not yet written") is done in version 1.5,
  pending the coach's approval.

### The coach's approval (2026-12-02), and the final state

The coach approved both policies on 2026-12-02, in this session: "I've approved both." Recorded in
`5627302`:

- **Donations policy 1.0**: header Approved; the [Approval](../policies/donations.md#approval) table
  records Charlie Clark, product owner and head coach, 2026-12-02, version 1.0. Open questions 3, 4,
  6 to 12 and 14 are "Accepted as a known gap, 2026-12-02", each with its cautious default; none is
  left open.
- **Website publishing policy 1.5**: header Approved; its
  [Approval](../policies/website-publishing.md#approval) table records version 1.5, 2026-12-02, and
  the version note says it was approved together with donations 1.0.

**One reading for the PM to check.** The coach's message approved both policies without a word on
the open questions. The approval checklist offered "accept each as a known gap with its default, or
ask the district before the page goes live", and the coach asked for nothing to be put to the
district, so the session recorded all ten as accepted known gaps. If the coach meant to ask the
district any of them first, that row becomes "Open" and blocks the page, in a version 1.1.

Then `uv run scripts/task_helper.py set-phase v1-e38-t01-district-donation-process Succeeded`.

### Acceptance criteria, final

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — answers with role, date, channel; written confirmation kept outside; unconfirmed answers open | PASS | The register as above; the coach confirmed it matches the district's email at approval (checklist item 1) and that the email is filed outside the repository (item 3) |
| ac2 — District process exactly as confirmed, and the account name | PASS | Payee, memo line and address confirmed by the coach at approval (item 2); the account name is the accepted default of question 3, written as the team's description |
| ac3 — Receipts section; "not legal or tax advice" near the top | PASS | As above |
| ac4 — Required wording, Restrictions, Platform boundaries | PASS | As above |
| ac5 — Donor recognition rules | PASS | As above |
| ac6 — the coach's approval recorded; linked from docs/README.md; change control | PASS | Approval table: Charlie Clark, product owner and head coach, 2026-12-02, version 1.0. `grep -c "policies/donations.md" docs/README.md` → `1`. [Review and change control](../policies/donations.md#review-and-change-control): a new URL, payee, memo line, address or wording is a version bump and re-approval, with t02's config in the same pull request |
| `district-conversation`: District confirmation recorded (custom) | PASS | The coach approved the policy, whose checklist items 1 to 3 are this criterion; question 15 in person and the coach's two instructions accepted by the PM's ruling 3 |
| `approval`: the coach approves the policy (custom) | PASS | Approved 2026-12-02, recorded in the Approval table |
| Goal `Succeeded` | PASS | `uv run scripts/validate_specs.py --require-succeeded v1-e38-t01-district-donation-process` → `v1-e38-t01-district-donation-process: Succeeded` |

### Final checks

Run on the final tree after the approvals and the phase change.

| Command | Result |
|---|---|
| `uv run scripts/validate_specs.py` | `OK: 692 files, 41 epics, 629 tasks, 22 releases` (warnings only, as before) |
| `uv run scripts/check_links.py` | `OK: 4015 relative links and anchors in 686 Markdown files` |
| `uv run scripts/docs_index.py --check-descriptions` | `All 73 indexed documents under docs/ have a description` |
| `uv run scripts/check_command_blocks.py --base origin/dev` | `OK: no # comments in 743 shell code blocks in 264 Markdown files (1 session reports changed since origin/dev)` |
| `uv run ruff check` / `uv run ruff format --check` | `All checks passed!` / `2175 files already formatted` |
| `uv run lint-imports` | `Contracts: 20 kept, 0 broken.` |
| pyright | Not run: no Python changed |
| `.venv/bin/python scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run` | **Stopped at its 115-second limit at 93%, no failure printed before the stop.** 51 test files, reached as in the first session through the task spec, this report and the documentation checks; load average 6.9 at the start. Under the PM's ruling of 2026-10-19 the rest is left to the pull request's CI, with no operator hand-off |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -q tests/docs/test_check_links.py tests/scripts/test_docs_index.py tests/scripts/test_check_command_blocks.py tests/architecture/test_single_interpreter_source.py tests/specs/test_validate_specs.py tests/specs/test_spec_index.py tests/scripts/test_validate_specs_prerequisites.py` | `330 passed in 7.42s`: the tests that read the two policies, this report and the spec |

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-02

**Notes:**

Accepted. ac1 to ac6 and every node pass, and the Goal is `Succeeded`.

* **The answers are recorded as ruled.** Each register row gives the answerer's role, the date and the
  channel, never a name. The delivery address and the two receipt routes are on rows of their own,
  sourced to the head coach, so nothing presents his instruction as the district's answer (ruling 3).
* **The policy is complete and conservative.**
  * Check only, with the payee and memo line verbatim, and no payment URL.
  * Receipts come only from the district.
  * Recognition only by written opt-in, in the donor's chosen form, never with an amount.
  * The ten questions not asked carry their cautious defaults.
  * The account name is presented as the team's own description, never as an official name.
* **The session's one reading is right.** The coach approved both policies without asking for any open
  question to go to the district, so the ten are accepted known gaps with their defaults. Asking one
  later is a version 1.1.
* **Website publishing 1.5 is as ruled.** "The approved payment URL or, where there is none, the
  approved check instructions" in Donations 2 and 3 and checklist item 9, and the "not yet written"
  correction. It loosens nothing, no rule number changed, and it was approved with donations 1.0.
* **The deviations (no business-office answer, Q15 in person, the account name as a default) are
  settled by the rulings and the coach's approval.**
* **The checks.** The doc checks and the 330 tests that read the two policies pass. The affected set
  stopped at 93% of its bound with no failure, so it is left to the pull request's `ci`. **Merge on a
  green `ci`.**
* **Next:** the PM amends `v1-e38-t02` for check instructions. Its context prompt carries the
  amendment, so it can start as soon as this merges.

`scripts/task pr`
