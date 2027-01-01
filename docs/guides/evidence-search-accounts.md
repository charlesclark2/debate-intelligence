<!-- docs-index: For the coach and students: accounts for the team evidence search, first sign-in, the authenticator app, the backup email, resets, lost phones, who may cut a card on the web, how the coach sees what debaters cut, and how often they use the site -->
# Signing in to the team evidence search: a guide for the coach and students

The team evidence search is at **<https://tub.wfbdebate.com/>**. It works in Chrome on a school
Chromebook and at home. You sign in with a username and password the coach gives you, and a code
from an authenticator app on your phone. There is no Google or school sign-in, and nobody can make
their own account: the coach makes every one.

How it is built: [ADR-0019](../adr/0019-student-search-pilot-stack-sign-in-and-hosting.md),
section (d). How it is set up in AWS: [the pilot's runbook](../runbooks/evidence-search.md).

- [For students](#for-students)
  - [Your first sign-in](#your-first-sign-in)
  - [Choosing an authenticator app](#choosing-an-authenticator-app)
  - [Every sign-in after that](#every-sign-in-after-that)
  - [The optional backup email](#the-optional-backup-email)
  - [A new phone, a lost phone, a forgotten password](#a-new-phone-a-lost-phone-a-forgotten-password)
  - [Downloading cards](#downloading-cards)
  - [Cutting a card](#cutting-a-card)
  - [What your coach can see](#what-your-coach-can-see)
  - [Asking for a feature](#asking-for-a-feature)
  - [Reviewing the site](#reviewing-the-site)
- [For the coach](#for-the-coach)
  - [Before you start](#before-you-start)
  - [Adding a student](#adding-a-student)
  - [A student with no phone](#a-student-with-no-phone)
  - [Resetting a password or a phone](#resetting-a-password-or-a-phone)
  - [Suspending and removing accounts](#suspending-and-removing-accounts)
  - [Web cutting: the switch, the spend and who may cut](#web-cutting-the-switch-the-spend-and-who-may-cut)
  - [Seeing what debaters cut](#seeing-what-debaters-cut)
  - [Seeing how the site is used](#seeing-how-the-site-is-used)
  - [Reading what debaters asked for](#reading-what-debaters-asked-for)
  - [Reading what debaters think of the site](#reading-what-debaters-think-of-the-site)
- [When something goes wrong](#when-something-goes-wrong)

## For students

### Your first sign-in

You need three things: the **username** and **temporary password** the coach gives you in person,
and your phone with an authenticator app on it ([which app](#choosing-an-authenticator-app)). The
temporary password works for seven days; after that, ask the coach for a new one.

**Install the authenticator app before you open the link.** The sign-in is timed, and installing an app
can take longer than a step allows ([how long each step has](#how-long-each-step-has)).

1. Open <https://tub.wfbdebate.com/>. You are sent to the sign-in page, at `auth.tub.wfbdebate.com`.
2. Enter your username and the temporary password.
3. Choose your own password: at least 12 characters. A short sentence you will remember works well.
   Nobody else, the coach included, can see it.
4. Set up two-step sign-in. Choose the **authenticator app** here. Open the app on your phone,
   choose to add an account by scanning a QR code, and scan the code on the screen. The app now
   shows a six-digit code that changes every 30 seconds. Type the code it shows.
5. You are signed in.

If at step 4 you chose **email** instead, the search then asks you to set up the authenticator app
as well, on its own *Set up your authenticator app* page; that is expected. Scan its QR code the
same way and enter a code. Email codes are only a backup; your account needs the app first.

**On a shared Chromebook, sign out when you finish**: the *Sign out* button is in the menu on every
page. The search also signs you out on its own after an hour without using it, and twelve hours after
you signed in.

#### How long each step has

| Step | Time |
|---|---|
| All of it, from opening the link to being signed in | 15 minutes |
| Choosing your own password (step 3) | 8 minutes |
| Two-step sign-in (step 4) | 3 minutes |
| The search's own *Set up your authenticator app* page, if you see it | 15 minutes |

The times for steps 3 and 4 are from the documentation of Amazon, which runs the sign-in page. Amazon
also says that it may stop a sign-in that takes more than five minutes in all. **It does stop a slow
one.** When we tried it on 27 December 2026, the code from the app was entered about four minutes after
the temporary password, and the page said *Session expired. Login again.* So have your phone in your
hand, and do the steps without a break.

#### If the time runs out

Nothing is lost, and your account still works.

1. Close the window, and open <https://tub.wfbdebate.com/> in a new one. If you can't get in there,
   close every Chrome window and use an Incognito window: open Chrome's menu (the three dots) and
   choose *New Incognito window*. If your Chromebook doesn't offer that, tell the coach.
2. Sign in with the password you chose at step 3. If you had not chosen one yet, use the temporary
   password.
3. If a page asks you to set up the authenticator app again, delete the first entry for the search from
   your app. Then scan the new QR code and enter the code it gives. Codes from the first entry no longer
   work.

Ask the coach for a reset only if neither password works in an Incognito window, or you can't open one.

### Choosing an authenticator app

Any authenticator app that scans a QR code works. Common free ones:

- **Google Authenticator** (iPhone and Android);
- **Microsoft Authenticator** (iPhone and Android).

The app stays on your phone. It needs no account, and the search never sees what else is on your
phone. If you do not have a phone, tell the coach: there is a [way for that](#a-student-with-no-phone).

### Every sign-in after that

Open <https://tub.wfbdebate.com/>, enter your username and password, then the six-digit code your
authenticator app shows for the team evidence search.

### The optional backup email

You can add an email address as a second way to get a sign-in code, for a day your phone is not with
you. It is optional. The search uses it only to send you codes.

1. Sign in and open **Your account** (in the menu).
2. Under *Backup email*, enter your address and choose **Send a code**.
3. Enter the six-digit code from the email and choose **Confirm**.

From then on, the sign-in page asks each time which you want: a code from the app or a code by
email. To stop using the address, choose **Remove the backup email** on the same page.

### A new phone, a lost phone, a forgotten password

In the pilot you cannot move the authenticator app to a new phone yourself. The coach resets your
account instead: you get a new temporary password from the coach, and at your next sign-in you choose
a new password and set up the authenticator app on your phone, as on your [first
sign-in](#your-first-sign-in).

- **A new phone**: ask the coach for a reset, and have the new phone with you when you next sign in.
  Afterwards, delete the old entry from the authenticator app; it no longer works.
- **A lost phone**: ask the coach for a reset. With a backup email you can still sign in with an
  email code until then.
- **A forgotten password**: there is no "forgot password" link. Ask the coach for a reset.
- **The sign-in page asks you to set up an authenticator app** when it is not your first sign-in and
  the coach has not just reset your account: tell the coach.

### Downloading cards

**Download .docx** on a card's page saves that card as a Word file, and **Download cart** saves every
card you added to the cart as one file. The file starts with its pocket heading and then your cards,
with no header page before them. Type a name in **Pocket name** beside the button to give the pocket
your own name, up to 80 characters; left blank, it is "Team evidence search". The cards are copied
from the files teams disclosed and are not checked by the search, as their pages say.

### Cutting a card

**Cutting a card.** Your coach can see everything you cut on the site: your sentence, your link and the card. Your coach
can see it for 90 days, even if you take it off your list. Other students can't see it. Use it for debate work only.

**If the page says your coach has stopped card cutting for your account,** you can't start a new cut until your coach gives it back. A
cut that was already running finishes. You can still search, and open the cuts on your list. Talk to your coach.

**When the cite is not finished.** Sometimes the site can check every word of a card but can't confirm its author, title,
publication or date. You still get the card, and your list says *Card ready, cite not finished*. You can't copy or download
it until you finish the cite on its page:

1. Open the article from the card's page and find each missing part there. Don't guess.
2. Under **Finish the cite**, type in what you found. There is a field for each missing part. Put a semicolon between two
   authors. For an organization, tick *This is an organization, not a person*. For a date, the year is enough if the article
   gives no more.
3. If the article doesn't give an author or a date, tick *The article names no author* or *The article gives no date*. If you
   aren't sure, ask your coach.
4. Choose **Save the cite**. **Copy card** and **Download .docx** then appear.

The cite ends with a note that names the parts you typed, such as "author and date added by hand, not confirmed". Leave the
note in. The site can't tell whether what you typed is right, so check the whole cite before you use the card. To fix a
mistake, open **Change what you added** on the card's page. If you copied or downloaded the card before, do it again. Your
coach can see what you type there for 90 days.

A card that joins two parts of the article that are far apart can't be copied or downloaded at all, so its page doesn't ask
you to finish the cite. Cut it again and ask for one claim.

### What your coach can see

Your coach can see how often you sign in and search, and how many cards you open, add to the cart, copy and download. Your
coach sees the counts here, not which cards or what you searched for. The search page and *Your account* say this too. What you
cut is different: your coach can see [all of that](#cutting-a-card). Your coach can also read every [feature
request](#asking-for-a-feature) and every [review](#reviewing-the-site) you send, and can see that it came from you.

### Asking for a feature

Open **Request a feature** in the menu, say what you would like this site to do, and press **Send to your coach**. Don't type
anyone's name or paste a card. A request can be up to 2,000 characters, and you can send 5 a day.

Your coach reads it with your username. You can't see it again or take it back, so tell your coach if you want one deleted. Your coach may
post the idea, without your name, on the public page where work on this site is tracked. A request is kept for one year at
most.

### Reviewing the site

Once you have used the site on three different days, a small box on the search page may ask "How is this site working for you?". You
don't have to answer, and you can search without touching it. Choose one of the four answers, add what we should fix or add first if
you like, and press **Send**. Or press **Not now** or the Escape key. Don't type anyone's name.

You are asked at most once in 30 days, whether you answer or not. Your coach reads your answers with your username. You can't see them again or
take them back, so tell your coach if you want them deleted. They are kept for one year at most.

## For the coach

You manage accounts from your Mac with `debate-research tub users`. Every command acts on one
environment: `--env prod` for students, `--env dev` for the maintainer's and synthetic test
accounts only (the dev pool never holds a student, ADR-0013, except at most two pilot validation
students until the pilot's promotion to prod, whose dev accounts you remove then: data-use policy
1.18). Each command writes one record to the
pilot's audit log, naming the account by its internal identifier and never by username.

| You want to | Command |
|---|---|
| Make an account | `tub users add` |
| See every account | `tub users list` (usernames, roles and who may cut; nothing else) |
| Reset a lost password or phone | `tub users reset` |
| Suspend an account, and undo it | `tub users disable`, `tub users enable` |
| Delete an account, its cuts and everything on it | `tub users remove` |
| Let a student with no phone use email | `tub users email-second-factor --allow` |
| Let one student cut cards on the web, or take it back | `tub users cutting <username> on`, `off` |
| Stop one student's web cutting at once, or give it back | On the site: [the buttons on a cut's page](#stopping-one-student) |
| Turn web cutting on or off for everyone, or see which | `tub cutting on`, `off`, `status` |
| See what web cuts cost | `tub cutting usage` |

### Before you start

Sign in to AWS and tell the commands which user pool to use. The pool id comes from Terraform's
output for the environment; `WT` is the checkout holding the Terraform (the main clone once the
pilot has merged).

**Operator command** (expected runtime ~1 min)
Where: your Mac, in `$WT`
```bash
WT=/path/to/your/checkout
cd "$WT"
aws sso login --sso-session debate
export TUB_USER_POOL_ID="$(terraform -chdir=infrastructure/envs/prod output -raw evidence_search_user_pool_id)"
aws sts get-caller-identity --profile debate-prod-tub-accounts --query Arn --output text
```
Success looks like an ARN containing `AWSReservedSSO_DebateProdTubAccounts`. For dev, use
`infrastructure/envs/dev` and `debate-dev-tub-accounts`. The commands use the profile
`debate-<env>-tub-accounts` unless `--profile` names another.

### Adding a student

A username is 3 to 32 lowercase letters, digits and dots, such as `debater.2027`. It is never an
email address, and the command refuses one. The student types it at every sign-in, so pick one
they will remember; it does not have to be their full name.

```bash
STUDENT='debater.2027'
uv run debate-research tub users add "$STUDENT" --role student --env prod
```
Success looks like:

```text
Created debater.2027 (student).
Temporary password, shown this once: abcd-efgh-jkmn-pqrs
Give it to the student in person. It works for 7 days, and they choose their own at the first sign-in.
```

The temporary password is shown only here, once. It is not in the audit log, and nobody can look it
up later: if it is lost, run `reset`. Give it to the student in person, not by email or message. For
another coach, use `--role coach`.

**Have the student install an authenticator app before they open the link.** The first sign-in is timed
([how long each step has](#how-long-each-step-has)). A student who runs out of time goes on with the same
account, from a new window ([what they do](#if-the-time-runs-out)). Run `reset` only if neither password
works in an Incognito window, or the Chromebook doesn't offer one.

`tub users list --env prod` shows every account's username, role and whether it may cut cards, and nothing
else, not even whether a student added an email.

### A student with no phone

A school Chromebook cannot run an authenticator app. For a debater with no phone, you can let a
verified email be their only second factor (PM ruling, 2026-10-19). Do it when you add them, or
later:

```bash
STUDENT='debater.2027'
uv run debate-research tub users add "$STUDENT" --role student --email-second-factor --env prod
```

```bash
STUDENT='debater.2027'
uv run debate-research tub users email-second-factor "$STUDENT" --allow --env prod
```

At their first sign-in, the student chooses **email** when the sign-in page asks how to get codes,
enters their address and confirms the code sent to it. From then on they sign in with a code by
email. On the account page they cannot remove that address, because it is their only second factor.
To withdraw the exception, run `email-second-factor` with `--withdraw`; at their next sign-in they
must set up an authenticator app.

Until AWS grants the pilot production email sending (the runbook's step 4), codes reach only
addresses the operator has verified, so check with the operator before relying on this.

### Resetting a password or a phone

```bash
STUDENT='debater.2027'
uv run debate-research tub users reset "$STUDENT" --env prod
```
Success looks like `Reset debater.2027 (student).` and a new temporary password, shown once. The reset
also removes the student's authenticator app and signs them out everywhere within five minutes. At
their next sign-in they choose a new password and set up the authenticator app again.

Reset when a student:

- has a new phone. Students cannot move the authenticator app themselves in the pilot (PM ruling,
  2026-10-20), so a reset is the only way;
- has lost their phone. One with a verified backup email can still sign in with email codes until
  you do;
- has forgotten their password;
- tells you the sign-in page asked them to set up an authenticator app when it was not their first
  sign-in and you had not just reset them. Someone else may have their password.

Give the new temporary password in person, as when [adding a student](#adding-a-student).

### Suspending and removing accounts

`disable` stops an account signing in and ends any open session within five minutes; `enable`
undoes it. `remove` deletes the account and everything on it, its web cuts and the email included, and
cannot be undone (the student would need a new account). It erases the student's cuts from
[your page of what debaters cut](#seeing-what-debaters-cut) too, their row from [how the site is
used](#seeing-how-the-site-is-used), [their feature requests](#reading-what-debaters-asked-for) and [their
reviews](#reading-what-debaters-think-of-the-site). The spend figures and the audit log are kept, under the account's internal identifier. So are
the team's totals of use, which hold no name.

```bash
STUDENT='debater.2027'
uv run debate-research tub users disable "$STUDENT" --env prod
```

```bash
STUDENT='debater.2027'
uv run debate-research tub users remove "$STUDENT" --env prod
```

Success looks like `Removed debater.2027. Its cuts, counts, requests and reviews are deleted. Any open session ends within five minutes.`

**If `remove` says the removal is not finished**, the account still exists, and it can neither sign in nor
start a cut. The message says why, and ends with the exact command to run again:

- **A cut may still be running.** Nothing is deleted yet. Run the command again after the time it gives, 27
  minutes later at most.
- **AWS did not answer, or your sign-in expired.** Some of its cuts may be gone already. Sign in again if it
  says so, and run the command. It carries on from where it stopped.

Do not run `enable` in between. If you change your mind, `enable` lets the student sign in again, but they can
start no web cut for up to a day.

If it says *the audit log could not record it*, the account is gone. There is nothing to run again: write down
the account id it prints, and the time. If it says *the mark that a coach had stopped its cutting may still be in the job table*,
the account is gone too and that is recorded. What may be left names nobody, and there is nothing to run again.

At the end of the season, run `tub users list --env prod` and remove everyone who has graduated or
left the team.

### Web cutting: the switch, the spend and who may cut

A student can cut a card on the web only when cutting is on **and** you gave it to that student **and** no coach has
[stopped that student](#stopping-one-student) on the site. Nobody has it until you give it. You need no grant yourself, and your own web
cuts have a student's limits.

**In dev you can go past your own limits, one cut at a time.** Once you reach your cuts a day, your $1.50 a day or your 6 requests
an hour, the form says which one, with your cuts and their cost so far. Tick *Cut one more card past my limit* to start that one cut.
The $0.75 a cut and the site's money for the day and the month still hold. Prod doesn't offer this.

**Do not turn cutting on until the PM says it is ready.** Then check first
[which commit the deployed worker is from](../runbooks/cut-worker.md#which-commit-the-deployed-worker-is-from).
`tub cutting on` changes nothing until you add `--worker-checked`, which says that you did. Without it, the command
says what the deployed worker must have.

```bash
uv run debate-research tub cutting on --env prod --worker-checked
```

```bash
uv run debate-research tub cutting off --env prod
```

`off` works at once: no new cut starts, and a running one stops before its next article. `status` says which it
is. The switch is off until you set it.

**Who may cut:**

```bash
STUDENT='debater.2027'
uv run debate-research tub users cutting "$STUDENT" on --env prod
```

Use `off` to take it back. Either takes effect within five minutes, and a cut that is already running finishes.
For a new account, `tub users add` takes `--cutting`. In `tub users list`, the *Cutting* column says `yes`, `no`,
`as coach`, or `stopped` for a student you gave cutting whom a coach has stopped on the site. `yes, unless stopped` means that
the site's stops could not be read just then.

### Stopping one student

**On the site, it holds from the student's next request.** Sign in and open **Coach**, then **What debaters cut**, the debater, and
any of their cuts. Under *This student's cutting*, press *Stop cutting*, and *OK* when it asks. A cut that is running finishes. The
student can still search, and is told that their coach has stopped cutting for their account and to talk to their coach.

**It lasts until a coach gives it back.** Press *Give cutting back* in the same place, on any of that student's cuts. If the
student has no cut from the last 90 days, there is no page to press it on, and the command below does it.

**The stop and `tub users cutting` are two separate things,** and either one is enough to keep a student from cutting:

| | What it does to the grant | What it does to a stop |
|---|---|---|
| *Stop cutting* on the site | Nothing | Makes it |
| *Give cutting back* on the site | Nothing: a student whose grant you took back still can't cut | Ends it |
| `tub users cutting <username> off` | Takes it back, within five minutes | Nothing |
| `tub users cutting <username> on` | Gives it, within five minutes | Nothing. If a stop stands, it says that the student still can't cut, and since when |
| `tub users cutting <username> on --end-stop` | Gives it | Ends it |

```bash
STUDENT='debater.2027'
uv run debate-research tub users cutting "$STUDENT" on --end-stop --env prod
```

Success looks like `Gave cutting to debater.2027. The stop a coach made on the site is ended too. It takes effect within five
minutes.` and more. When no stop stood, the sentence about it isn't there.

**What it cost:**

```bash
uv run debate-research tub cutting usage --env prod
```

This shows this month so far, by day and by account, in Chicago's days. Add `--from 2027-01-04 --to 2027-01-10`
for other days. A cut that is still running, or whose cost is not known, counts at the full $0.75, and the column
*At the full $0.75* says how many do. *Declined* counts the cuts the model declined. *Past limit* counts the cuts you chose to start
past your own limit.

Three kinds of cut are left out of the count of cuts: one that failed before it cost anything; a student's card that joins two
distant parts of its article, which can't be copied or downloaded; and any cut, yours included, that its own $0.75 limit
stopped before a card was finished. The dollars of the last two stay in.

The report never shows what a student typed. It looks usernames up as it runs and keeps them nowhere, so an account you have
removed shows only its identifier.

No command here reads a cut. You see students' cuts on the site, where each opening is recorded ([how](#seeing-what-debaters-cut)).
Your AWS sign-in could still show one, because a delete written by hand could return the cut it was aimed at.

Web cuts have their own caps, which come out of the same $10 a day and $100 a month in prod as your own work
there, and out of dev's $30 and $239 in dev
([model spend](../process/branching-and-environments.md#the-v1-cli-channels-dev-pre-releases-and-stable-releases)).

### Seeing what debaters cut

**Seeing what debaters cut.** Sign in and open **Coach**, then **What debaters cut**. It lists every debater with a cut from
the last 90 days. Choose a debater to see their cuts, newest first, and choose a cut to see its card. Nothing alerts you, so
look at it regularly. To stop one student at once, press *Stop cutting* on one of their cuts ([how](#stopping-one-student)). To stop
everyone at once, run `tub cutting off`. Don't run `remove` until you have saved what you need, because it erases the student's cuts
from your page too.

**The figures beside each debater.** They are for the last 30 days, today included, in Chicago's days. *Cuts in the last 30
days* is every cut the debater asked for, whatever became of it. *Counted toward the daily limit* and the cost are the same
figures as `tub cutting usage` gives for those days, with the cost rounded up to a cent. A debater whose last cut was 31 to 90
days ago is still listed, with zeros. *Username not recorded* means that the cut is from before the site kept usernames.

**What cuts cost.** Open **Coach**, then **Spending and cards**. At the top is what web cuts cost this month and what is left of the
month's limit. In prod it shows dev's month too, or says that dev's figures can't be read, and then prod's are still right. The
table has a row for each debater who cut this month, in Chicago's days:

- *Cuts this month* and *Cost this month* are the figures `tub cutting usage` gives. So the first leaves out the same three
  kinds of cut, and can be lower than the number a debater asked for. The command prints four decimals. The page rounds the total up
  to a cent and shares the cents out so that the rows add up to it, so a row can be a cent less than on *What debaters cut*.
- *Cuts left today* is how many more cuts the site is sure to let that debater start today: whichever is smallest of their own
  two limits, the team's day and the team's month. It shows a number also when cutting is off, and then a sentence under the table says so.
  If the site can't read whether cutting is off, the sentence is missing, so `tub cutting status` is the sure answer.
  It also shows a number when you have taken cutting away from that debater or stopped them. The page doesn't say that,
  so check `tub users list`.
- *Coaches* is all of the coaches' own cuts together. *Removed accounts* is what accounts you have removed this month had cut:
  their names are gone, and their dollars still count.

The count of cards is of those cut on the site since the day it names, with yours. It leaves out a card that a debater can't save
because it joins two parts of an article. It never goes down, so it still has the cards of cuts that were erased.

**A gap in a cite.** When the site could not confirm a card's author, title, publication or date, the student must type in
each missing part, or say that the article gives no author or no date, before they can copy or download the card ([what the
student does](#cutting-a-card)). The debater's page and the cut's page say *Cite gap*, name the parts, and say whether the student has
added them and on what day. The cut's page shows what they typed, with *Added by the student, not confirmed* under it. **The
site can't tell whether what they typed is right,** so check it against the article. You can't change it there. The site never
shows you or the student the value it could not confirm. When a card also joins two distant parts of its article, the student
can't copy or download it, and is not asked to finish its cite.

**Your own cuts.** The site shows them only to you, for 7 days. They are not on *What debaters cut*. A gap in the cite of one
works as a student's does: finish the cite, and then you can copy or download the card.

### Seeing how the site is used

Sign in and open **Coach**, then **How the site is used**. It has a row for every debater who signed in within the last 90 days,
with their counts for the last 30 days, today included, in Chicago's days. Under it are the team's totals for each month, for
400 days. Use it to decide what to improve. Each time you open it, that is recorded.

| Column | What adds to it |
|---|---|
| *Sign-ins* | Each time a debater signs in, with the password and the code. Coming back while still signed in adds nothing |
| *Last sign-in* | The day of the last one. The site keeps no time |
| *Searches* | Each new search, one that finds nothing included. **Changing a filter is a new search and counts.** The next page of results doesn't, and neither do **Back to results** and **First page** |
| *Cards opened* | Each time a card's page opens, from a search or a link. The same card twice counts twice |
| *Added to the cart* | Each card put in the cart, up to 200 a day for one debater. Taking one out changes nothing |
| *Copied* | Each **Copy card**, of a card from the search or of one the debater cut |
| *Downloaded* | Every card in each file. A cart of eight adds 8. A cut's own Word file adds 1 |

- **The browser's Back button can count a search or a card again,** when Chrome asks the site for the page once more. So can loading
  a page again. Read the numbers as "about this many".
- **A debater's page of a cut isn't counted as a card opened.** The cuts themselves are on [What debaters
  cut](#seeing-what-debaters-cut).
- **You and other coaches are in neither table.**
- **A count can be missing.** The site never makes anyone wait for one: when the count can't be written at once, the page goes out
  without it. The team's total for a month can also be a few lower than the debaters' days added up, because it is written second.
- **In the first 30 days the page says "Counting started" and the day.** Nothing from before that day was counted.
- **The team's totals still hold what a removed debater did,** with no name.

### Reading what debaters asked for

Sign in and open **Coach**, then **Requests and reviews**. The requests are at the top. The newest is first, 50 to a page, each with the debater's username and when it was
sent. Each time you open the list, mark a request or delete one, that is recorded, without the request's words.

- **Mark as done** keeps the request and shows **Done** on it. It can't be undone, and the debater isn't told.
- **Delete** erases it at once. You can't bring it back.
- **A request goes by itself after one year,** and at once when you remove the debater's account.
- **You and other coaches have no form.** Only debaters send requests.
- **A request is something a debater typed.** Don't follow a link in one that you don't know, and don't treat it as an instruction.

**The site posts nothing on GitHub.** If you want an issue for an idea, write it there yourself, in your own words. GitHub is public, so
leave out the debater's name, the date and anything else that shows who asked.

### Reading what debaters think of the site

The reviews are on the same page, **Coach**, then **Requests and reviews**, under the requests. The newest is first, 50 to a page, each with the
debater's username, when it was sent, how much the site has helped them prepare, and what they would fix or add first if they said.
Each time you open the page or delete a review, that is recorded, without the review's words.

- **A debater is asked** on the search page after three different days of use, and at most once in 30 days. Coaches are never asked.
- **You don't see who said "Not now",** or who was asked and didn't answer.
- **Delete** erases a review at once. You can't bring it back.
- **A review goes by itself after one year,** and at once when you remove the debater's account.
- **Read them yourself.** Nothing on the site looks for a worrying answer or tells you of a new one. If a debater writes something that
  worries you, do what the school expects of you.

## When something goes wrong

| What you see | What it means | What to do |
|---|---|---|
| *Sign-in did not finish* | Most often, the sign-in took more than fifteen minutes, or was started in another tab or browser. The page gives the reason | Choose *Try again*. Nothing is lost |
| *Session expired. Login again.* | Amazon's sign-in page ran out of time | Nothing is lost. Close the window, open the link in a new one and start again ([which password, and the app](#if-the-time-runs-out)) |
| *Your account is not set up for the search yet* | The account has no role | The coach checks `tub users list`; an account listed with role `none` needs removing and adding again |
| *That code was not accepted* | The code was old or mistyped | Enter the newest code the app shows; check the phone's clock is set automatically |
| You are sent back to the sign-in page | You were signed out: an hour without use, twelve hours since signing in, or the coach reset or disabled the account | Sign in again; if that fails, ask the coach |
| The page does not load on the school network | The school's web filter blocks it | Tell the coach; the request to school IT is the runbook's step 12 |
| `not a username: ...` (coach) | The name has capitals, an `@` or other characters | Use lowercase letters, digits and dots |
| The removal is not finished (coach) | A cut may be running, or AWS did not answer | Run the command it prints, when it says ([more](#suspending-and-removing-accounts)) |
| `remove`, `cutting` or `usage` is refused for want of a permission (coach) | The environment's cutting permissions are not applied yet. Nothing was changed | Use `tub users disable` for now, and tell the operator: [the runbook](../runbooks/cut-worker.md#the-coachs-cutting-commands-and-their-permissions-v1-e42-t09) |
| `remove` says that it can't erase the account's counts yet, and names *How the site is used* (coach) | That environment's apply for the counts is not done. Nothing was changed | Use `tub users disable` for now, and tell the operator: [the runbook](../runbooks/cut-worker.md#how-the-site-is-used-v1-e42-t30) |
| `remove` says that it may not reach the feature requests the account sent yet, and names *Feature requests* (coach) | That environment's apply for feature requests is not done. Nothing was changed | Use `tub users disable` for now, and tell the operator: [the runbook](../runbooks/cut-worker.md#feature-requests-v1-e42-t31) |
| `remove` says that it may not reach the reviews the account sent yet, and names *Reviews of the site* (coach) | That environment's apply for reviews is not done. Nothing was changed | Use `tub users disable` for now, and tell the operator: [the runbook](../runbooks/cut-worker.md#reviews-of-the-site-v1-e42-t32) |
| *Your request wasn't sent* or *Your review wasn't sent. Try again in a minute.* | The site could not keep it | Try again. Your words are still in the form. If it goes on, tell the coach |
| *The requests can't be opened right now*, or *The requests and reviews* (coach) | They, or the record of what you did, could not be reached. If you had pressed a button, load the list to see whether it was done | Try again in a minute. If it goes on, tell the operator |
| *The counts can't be opened right now* (coach) | The counts, or the record that you opened them, could not be reached | Try again in a minute. If it goes on, tell the operator |
| `aws sso login --profile debate-prod-tub-accounts` (coach) | Your AWS sign-in expired | Run that command, then the one that failed |
| The audit record could not be written (coach) | The change was made but not recorded, and no password was shown | Run `reset` once AWS answers again |
