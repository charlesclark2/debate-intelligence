# Session report: v1-e09-t59-the-right-author-is-credited

| | |
|---|---|
| Task | `v1-e09-t59-the-right-author-is-credited` — A cite credits the people who wrote the source, or the organization that did |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t59-the-right-author-is-credited.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t59-the-right-author-is-credited.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t59-the-right-author-is-credited` |
| Session status | IN PROGRESS: ruled on 2026-12-26, being built. |

## Summary

**The article's page does name its two authors, in a line under the title. Our code cannot read that line's form,** so nothing contradicted
the metadata, which names one other person. `cite.choose` was never shown the line either.

I propose to read that form, and to let a page's own author line win over its metadata, unverified. In a scratch copy this gives the
article's card its two authors and shows the model both bios. No new prompt version is needed.

**Both of the coach's cards would then be UNVERIFIED, with the right author.** The article's card is VERIFIED today, with the wrong one.
The spec asks for this: an author is not verified where the page's own statements disagree.

[Nine questions](#questions) need a ruling.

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

## The proposal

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

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the cause, the two rules, the counts, and a ruling | NOT RUN | The proposal is above. The ruling is open. |
| ac2 to ac5, and the node's command | NOT RUN | No code before the ruling |

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
