<!-- docs-index: How a gift reaches the debate team's district activity account: the district's confirmed process, receipts, wording, restrictions and donor recognition -->
# Donations policy

| | |
|---|---|
| Policy version | 1.1 |
| Status | **Approved**, version 1.1, 2026-12-26. See [Approval](#approval). The donate page (`v1-e38-t02`) uses the [District process](#district-process) exactly as written, and the thank-you section (`v1-e38-t03`) follows [Donor recognition](#donor-recognition) |
| Owner | Charlie Clark (product owner and head coach) |
| Written by | v1-e38-t01-district-donation-process implementation session, 2026-11-12 (version 0.1 skeleton) and 2026-12-02 (version 1.0) |
| Applies to | Gifts from parents and supporters to the debate team's activity account held by the school district, and everything the public team website says or links to about them |
| Approved by | Charlie Clark, product owner and head coach, 2026-12-02 |
| Next review | Start of the 2027-28 season, or sooner if the district changes its payment method, payee, memo line, delivery address, receipts or required wording, or opens an online account for gifts |

This policy records how a gift reaches the Whitefish Bay debate team's activity account at the
school district, **exactly as the district confirmed it**, and the rules the team website follows
when it asks for one.

**It is not legal or tax advice.** Nothing here says how a gift is treated for tax purposes, and
nothing here speaks for the district on that question. Receipts and tax acknowledgments are the
district's to issue and to word; where the district has not answered a question, this policy
records it as open rather than guessing.

The district owns the account and the rules for giving to it. This policy repeats what the
district said; it never infers, extends or softens it. An answer the district has not given is an
[open question](#open-questions), not a rule. Where this policy sets a cautious default for one,
the default is the team's own choice, and it says so.

**In short:** a gift is a check made payable to "Whitefish Bay School District", with "Debate" in
the memo line, mailed to the high school's main office. There is no online way to give, so the
donate page links to no payment site. Receipts come only from the district. A donor is thanked on
the site only with their written opt-in, in the form they choose, and never with an amount.

## Scope

**In scope**

- Gifts to the debate team's activity account held by the school district: how a donor gives, how
  the gift is designated to the debate team, who issues receipts and tax acknowledgments, the
  wording the district requires or prohibits, and the district's restrictions on gifts.
- What the public team website at `wfbdebate.com` says about giving and where it links: the donate
  page (`v1-e38-t02`) and opt-in donor recognition (`v1-e38-t03`), in the dev preview and in prod.

**Out of scope, and covered elsewhere**

| Subject | Where it lives |
|---|---|
| Fundraising by a parent booster group, its accounts and its own receipts | Not covered. The district was not asked about a booster group ([open question 12](#open-questions)), so the site does not mention one and does not raise money for one under this policy |
| What the website may publish about students, and the website side of donations (no payment forms, no donor data, no gift amounts) | [`docs/policies/website-publishing.md`](website-publishing.md), including its [Donations](website-publishing.md#donations) section. This policy cites it rather than copying it |
| The donate page's code and its build-time checks | `v1-e38-t02` |
| The donor recognition section and its opt-in validation | `v1-e38-t03` |

## Questions for the district

These are the questions drafted for the district business office and the activities director.
On 2026-11-14 Charlie sent a shortened email asking questions 1, 2, 5 and 13, so as not to
overwhelm the district, with an offer to meet; he asked question 15 in person. The others were not
asked. Each question not answered by the district stays open in the
[Confirmation register](#confirmation-register) and in [Open questions](#open-questions), with the
team's cautious default.

**Payment method**

1. **Online giving.** Is there an online payment portal where a supporter can give to the debate
   team's activity account? If so, what is the exact link the team website should use, and does
   it go straight to the debate team's account, or does the donor choose the account from a list
   (and under what name)?
2. **Giving by check.** For a gift by check: the exact payee, what to write on the memo line so the
   gift reaches the debate team's account, and where to mail it or drop it off.
3. **Account name.** How the district wants the debate team's activity account named on the
   website.
4. **Other methods.** Whether the district prefers online or check, and whether any other method
   (cash, card in person) is accepted or should not be offered.

**Receipts and tax acknowledgments**

5. **Receipts.** Who issues receipts and tax acknowledgments for gifts to the account, whether a
   donor receives one automatically, and how a donor asks for one.
6. **Tax wording.** What, if anything, the website may say about the tax treatment of a gift: the
   district's exact wording, or an instruction to say nothing and refer donors to the business
   office. The team will not describe tax treatment in its own words.

**Wording**

7. **Required or prohibited wording.** Any wording the district requires on a page that asks for
   gifts (for example, about the district or about how gifts are used), and any wording it does not
   allow.

**Restrictions**

8. **Gifts for one student.** Whether a gift may be earmarked to benefit an individual student
   (one student's fees or travel), or must go to the team as a whole.
9. **Gift-acceptance thresholds.** Whether a gift above some amount needs approval or a
   gift-acceptance form, and who approves it.
10. **In-kind gifts.** Whether gifts of goods or services (supplies, food, travel, judging) are
    accepted, and through whom.
11. **Employer matching.** Whether the district accepts employer matching gifts, and what a donor's
    employer should be told, or whom the donor should contact.
12. **Booster group.** How gifts to the district account relate to any parent booster group, and
    whether the website should mention a booster group or keep the two separate.

**Recognition, changes and approval**

13. **Thanking donors publicly.** Any district rule about naming or thanking donors publicly.
14. **Changes.** Who will tell the team if the portal link, payee or required wording changes.
15. **Approval before the page goes live.** Whether the team needs any approval before the page
    goes live, for example a fundraising approval form, or a review of the page by the district's
    communications office.

## Confirmation register

Each row records an answer: the question, the answer as given, the role of the person who answered,
the date and the channel. **The written confirmation itself (the district's reply email of
2026-12-02) is kept by Charlie outside this repository**, and is not quoted here. No district
email address, account number or donor name is ever entered here.

Two details come from the head coach rather than the district: the high school's mailing address
for checks (question 2) and the routes by which a donor asks for a receipt (question 5). Each has
its own row, so the register never presents the coach's instruction as the district's answer.

| # | Question | Answer | Answered by (role) | Date | Channel |
|---|---|---|---|---|---|
| 1 | Online giving | The district has no online account for gifts or donations. There is no payment portal and no payment URL | Activities director | 2026-12-02 | Email |
| 2 | Giving by check | Checks are made payable to "Whitefish Bay School District", with "Debate" in the memo line. The high school accepts them and deposits them into the debate team's account | Activities director | 2026-12-02 | Email |
| 2 | Giving by check: delivery | A check is mailed to Whitefish Bay High School's main office, 1200 East Fairmount Avenue, Whitefish Bay, WI 53217 | Head coach | 2026-12-02 | Coach's instruction, recorded by the PM |
| 3 | Account name | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 4 | Other methods | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 5 | Receipts | The district can give a receipt when a donor needs that documentation | Activities director | 2026-12-02 | Email |
| 5 | Receipts: how a donor asks | From the high school's main office directly, or by asking the coach, who passes the request to the district. The receipt always comes from the district | Head coach | 2026-12-02 | Coach's instruction, recorded by the PM |
| 6 | Tax wording | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 7 | Required or prohibited wording | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 8 | Gifts for one student | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 9 | Gift-acceptance thresholds | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 10 | In-kind gifts | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 11 | Employer matching | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 12 | Booster group | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 13 | Thanking donors publicly | Donors may choose to be acknowledged or to stay private | Activities director | 2026-12-02 | Email |
| 14 | Changes | Open: not asked. Cautious default in [Open questions](#open-questions) | | | |
| 15 | Approval before the page goes live | No approval form and no review by the district's office is needed | Activities director | 2026-12-02 | In person |

## District process

This is the only source the donate page's configuration (`v1-e38-t02`) may use. It is copied
exactly from the [Confirmation register](#confirmation-register).

**There is no online way to give.** The district has no online account for gifts or donations
(question 1), so there is **no approved payment URL**, and the donate page links to no payment
site, portal or crowdfunding page.

**A gift is given by check** (question 2):

| | |
|---|---|
| Payee | `Whitefish Bay School District` |
| Memo line | `Debate` |
| Delivery | Mail to Whitefish Bay High School's main office: `1200 East Fairmount Avenue, Whitefish Bay, WI 53217` |
| Where it goes | The high school accepts the check and deposits it into the debate team's account with the district |

The payee and the memo line are the district's own words, confirmed in writing, and the page shows
them exactly as written above. The delivery address is the head coach's instruction.

**How the page names the account.** The district was not asked how it wants the account named
(question 3). Until it answers, the page describes it in these words, which are the team's own
plain description and not a name the district gave: **"the debate team's account with the
Whitefish Bay School District"**. The page does not present them as the account's official name.

**Other methods.** The district was not asked about other methods (question 4). The page offers a
check only: no cash, no card, no bank transfer and no online payment.

## Receipts and tax acknowledgments

**Only the district issues a receipt.** The district can give a receipt when a donor needs that
documentation (question 5). A donor asks for one in either of two ways:

- from Whitefish Bay High School's main office directly, or
- by asking the coach, who passes the request to the district.

Either way **the receipt always comes from the district.** Coaches, the team and the platform never
issue a receipt or a tax acknowledgment, never draft one for the district, and never say on the
district's behalf that a gift has been received or how much it was.

**Nothing about tax treatment.** The district was not asked what the site may say about tax
(question 6). The page therefore says nothing about whether a gift is tax-deductible or how it is
treated for tax purposes. A donor who needs documentation asks for the district's receipt, as
above. This policy is not legal or tax advice, and the page gives none.

## Required wording

The district was not asked for required or prohibited wording (question 7), so **no wording is
mandated beyond the payee and the memo line**. Those two are confirmed in writing and are shown
verbatim:

- Payee: `Whitefish Bay School District`
- Memo line: `Debate`

No other sentence on the donate page is the district's wording, and the page does not present any
as if it were. If the district later supplies wording, it is added here verbatim under
[Review and change control](#review-and-change-control) before the page uses it.

The page's own copy also follows the [Receipts and tax acknowledgments](#receipts-and-tax-acknowledgments)
section above: no claim about tax treatment, and no suggestion that the team issues a receipt.

## Restrictions

None of these was asked of the district. Each line below is the **team's cautious default**, not a
district rule, and each stays an [open question](#open-questions) until the district answers it.

| # | Subject | What the page does |
|---|---|---|
| 8 | Gifts for one student | Gifts go to the team as a whole. The page never offers to set a gift aside for an individual student, never names a student as a beneficiary, and never invites a donor to write a student's name on the memo line |
| 9 | Gift-acceptance thresholds | No threshold is stated. The page mentions no amount above which approval is needed, and suggests no gift amounts |
| 10 | In-kind gifts | Not offered or mentioned. The page asks only for checks |
| 11 | Employer matching | Not offered or mentioned |
| 12 | Booster group | Not mentioned. The page raises money only for the district account |

## Platform boundaries

These hold in every environment: the dev preview, prod, this repository, continuous integration and
AWS. They match the website publishing policy's [Donations](website-publishing.md#donations)
section, which governs the site's side of them.

1. **Link-out only, and today there is nothing to link to.** The platform never handles money. If
   the district ever opens an online account, the donate page may link to its single approved URL
   and nothing else, after that URL is recorded in [District process](#district-process) under
   [Review and change control](#review-and-change-control). **Today the district has no online
   account, so the donate page shows check instructions only**: the payee, the memo line and the
   mailing address from [District process](#district-process), exactly as written there.
2. **No payment form and no card field.** The donate page has no form, input, card or bank field,
   payment iframe, payment-provider script, wallet button or `cc-*` autocomplete attribute, and no
   crowdfunding or fundraising-platform embed.
3. **No donor personal data stored.** No donor's name, email address, postal address, phone number,
   gift amount, check image or opt-in document is collected, logged, proxied or stored by the site,
   this repository, continuous integration or AWS. A donor's check goes to the district; the
   platform never sees it, and never receives a list of donors from the district.
4. **The check instructions live in a reviewed configuration file**, built by `v1-e38-t02` from this
   section, not in copy a coach edits, so editing page copy cannot change where money goes. A change
   to the payee, memo line or address is a change to this policy first.

## Donor recognition

The district's answer (question 13): **donors may choose to be acknowledged or to stay private.**
The rules below are the ones the thank-you section (`v1-e38-t03`) implements. Anything touching a
student follows the website publishing policy, which this section cites rather than copies.

1. **Written opt-in, or no listing.** A donor is listed only after giving the coach a written opt-in
   (an email or a signed note is enough). A donor who has not opted in, or who chose to stay
   private, is not listed and is not mentioned. Silence is never consent.
2. **In the form the donor chooses.** The display name is exactly the form the donor wrote, for
   example "The [family name] family" or "Anonymous", with an optional season. The coach does not
   shorten, expand or correct it.
3. **No gift amounts, ever.** This policy does not allow them: no amount, no range, no tier by
   amount, no ranking of donors and no named thermometer. The same holds in the website publishing
   policy's [Donations](website-publishing.md#donations) 7.
4. **No student in a display name.** A display name never names a student or describes a family in
   a way that identifies one ([Donations](website-publishing.md#donations) 6). If a donor's chosen
   form would, the coach asks the donor for another form rather than publishing it.
5. **Withdrawal on request.** A donor may withdraw at any time, with no reason needed. The entry is
   deleted and the site republished, under the website publishing policy's
   [Removal on request](website-publishing.md#removal-on-request).
6. **The opt-in record stays outside the platform.** The coach keeps each written opt-in outside
   the platform and this repository. The site holds only an **opaque opt-in reference** (for
   example `OPT-2026-007`) that points to it, never the opt-in itself, the donor's contact details
   or the gift.

## Open questions

Every question below was **not asked** of the district. Each has a cautious default that the team
follows until the district answers, and **none is a rule the district made**. Status as recorded
at the version 1.0 approval on 2026-12-02: **accepted as a known gap** means Charlie knowingly
approved the policy without the district's answer, and the page follows the default.

| # | Question | Status | Cautious default until answered | Who resolves it | What it blocks |
|---|---|---|---|---|---|
| 3 | How the district wants the account named | **Accepted as a known gap**, 2026-12-02 | The page says "the debate team's account with the Whitefish Bay School District", as the team's description, not an official name | Charlie, with the activities director | Nothing, while the default holds |
| 4 | Other methods of giving | **Accepted as a known gap**, 2026-12-02 | Check only | Charlie, with the activities director | Nothing, while the default holds |
| 6 | What the page may say about tax treatment | **Accepted as a known gap**, 2026-12-02 | Say nothing about tax treatment; a donor who needs documentation asks for the district's receipt | Charlie, with the district | Nothing, while the default holds. Any tax wording on the page waits for the district's own words in writing |
| 7 | Required or prohibited wording | **Accepted as a known gap**, 2026-12-02 | No district-mandated wording beyond the payee and memo line | Charlie, with the district | Nothing, while the default holds |
| 8 | Gifts earmarked for one student | **Accepted as a known gap**, 2026-12-02 | Gifts go to the team as a whole, never earmarked for a student | Charlie, with the district | Nothing, while the default holds |
| 9 | Gift-acceptance thresholds | **Accepted as a known gap**, 2026-12-02 | No threshold stated on the page | Charlie, with the district | Nothing, while the default holds |
| 10 | In-kind gifts | **Accepted as a known gap**, 2026-12-02 | Not offered or mentioned | Charlie, with the district | Nothing, while the default holds |
| 11 | Employer matching | **Accepted as a known gap**, 2026-12-02 | Not offered or mentioned | Charlie, with the district | Nothing, while the default holds |
| 12 | A parent booster group | **Accepted as a known gap**, 2026-12-02 | Not mentioned | Charlie, with the activities director | Nothing, while the default holds |
| 14 | Who tells the team of a change | **Accepted as a known gap**, 2026-12-02 | The coach tells the PM if the payee, memo line or delivery address changes, and the change goes through [Review and change control](#review-and-change-control) | Charlie, with the activities director | Nothing, while the default holds |

Questions 1, 2, 5, 13 and 15 are answered in the [Confirmation register](#confirmation-register).

## Review and change control

- This policy is reviewed at the start of each season, and immediately whenever the district
  changes its payment method, payee, memo line, delivery address, receipts or required wording, or
  opens an online account for gifts.
- Changes are made by pull request against this file, with the version bumped in the header and the
  [Approval](#approval) section re-recorded.
- **A new payment URL, payee, memo line, delivery address or district wording is a version bump
  and needs Charlie's re-approval before the page uses it.** The donate page's configuration
  (`v1-e38-t02`) is updated in the same pull request, so the page and this policy never disagree. A
  payment URL is recorded only once the district has confirmed it in writing.
- An answer from the district to an [open question](#open-questions) is recorded in the
  [Confirmation register](#confirmation-register) with the answerer's role, the date and the
  channel, and the default it replaces is removed in the same version.
- Any other change that loosens a rule needs Charlie's approval before it takes effect; a change
  that tightens one takes effect on merge.
- Downstream specs cite this file by path rather than copying its rules, so there is one source of
  truth.

## Approval

**Version 1.1 of this policy is approved.** The donate page (`v1-e38-t02`) may publish the check
instructions in [District process](#district-process), exactly as written there, and the thank-you
section (`v1-e38-t03`) may list donors under [Donor recognition](#donor-recognition), each still
subject to the website publishing policy's
[Pre-publication checklist](website-publishing.md#pre-publication-checklist).

The standing rule for every future version: until the table below records Charlie's approval of a
version, nothing that version changes is used on the site.

Version 1.0 was approved together with version 1.5 of the
[website publishing policy](website-publishing.md#approval), which stops calling this policy "not
yet written" and lets its [Donations](website-publishing.md#donations) rules name check
instructions where there is no payment URL. Each is recorded in its own policy's Approval table.

What Charlie confirmed in approving version 1.0:

1. The [Confirmation register](#confirmation-register) matches the district's reply email of
   2026-12-02 and the in-person answer to question 15: the roles, the dates and the channels.
2. The payee (`Whitefish Bay School District`) and memo line (`Debate`) in
   [District process](#district-process) are exactly what the district wrote, and the mailing
   address is the one checks should go to.
3. The district's written confirmation is filed outside this repository.
4. Each [open question](#open-questions) is accepted as a known gap with its cautious default.

| Field | Value |
|---|---|
| Policy version | 1.1 |
| Approved by | **Charlie Clark** |
| Role | Product owner and head coach |
| Approval date | **2026-12-26** for version 1.1; **2026-12-02** for version 1.0 |
| Changes in version 1.1 | One correction, no rule changed. The public site is `wfbdebate.com`. Approved by Charlie Clark on 2026-12-26 |
| Scope of approval | Every section of version 1.0, carried into 1.1 unchanged apart from the site's address, from [Scope](#scope) to [Review and change control](#review-and-change-control) |
| Open questions resolved | 1 (no online account), 2 (payee, memo line, delivery), 5 (receipts), 13 (thanking donors), 15 (no approval needed before the page goes live) |
| Open questions accepted as known gaps | **3, 4, 6, 7, 8, 9, 10, 11, 12 and 14**, each with the cautious default in [Open questions](#open-questions). None was asked of the district; none gates the page |
| Open questions left open | None |

A later version is approved by editing this table in a pull request, with the version bumped in
the header.

## References

- [docs/policies/website-publishing.md](website-publishing.md): what the website may publish, its
  [Donations](website-publishing.md#donations) section on what the site may do, and
  [Removal on request](website-publishing.md#removal-on-request).
- [docs/policies/caselist-data-use.md](caselist-data-use.md): the style this policy follows.
- Architecture proposal
  [§14 Security, Privacy, and Student Safety](../architecture/architecture_proposal.md#14-security-privacy-and-student-safety).
- Specs that depend on this policy: `plan_specs/v1/e38-donations/` (t02 donation page, t03 donor
  recognition).
