# ADR-0023: In prod, the coach's command line may cut cards through the Claude API, and web cutting stays on Bedrock

- Status: Accepted
- Date: 2026-12-24
- Deciders: Charlie Clark (coach), for the providers, the key, the policy and the quota request; the PM, for the routing
  files, the order of work and this record
- Architecture references:
  - [§5 AWS Cloud Architecture](../architecture/architecture_proposal.md#5-aws-cloud-architecture)
  - [§10 LLM and Retrieval Model Strategy](../architecture/architecture_proposal.md#10-llm-and-retrieval-model-strategy)
  - [§14 Security, Privacy, and Student Safety](../architecture/architecture_proposal.md#14-security-privacy-and-student-safety)

## Context

Cutting a card takes two model calls: `card.select` chooses the passage and `card.markup` underlines it. In dev, the
coach's command line selects on Sonnet 5.5 through Anthropic's own API (the Claude API). Prod runs both prompts on
Sonnet 4.6 through Amazon Bedrock, and so does the worker that cuts cards for students on the tub
([ADR-0021](0021-students-cut-a-card-on-the-tub.md)).

Prod could not move to Sonnet 5.5, whatever the scores said:

- **Bedrock's quota for Sonnet 5.5 is 0** in us-east-1, us-east-2 and us-west-2. The operator read it on 2026-12-24.
- **Prod's settings file refuses the Claude API key** by name.
- **One routing file serves both.** The worker reads prod's file and refuses to start if any route in it leaves Bedrock,
  so moving the command line alone would stop web cutting.
- **The two have different privacy rules.** The coach cuts public articles, which the
  [data-use policy](../policies/caselist-data-use.md) does not cover. A student's sentence is covered, and may go to
  Bedrock only, where nothing is retained. Anthropic's own service keeps inputs and outputs for up to 30 days by default.

No candidate on Sonnet 5.5 passes the promotion gate today, so this record decides where one may run once it does.

## Decision

1. **The coach's command line may use the Claude API in prod** for `card.select`, `card.markup` and their repair calls,
   once a candidate passes the gate. Until then it stays on Sonnet 4.6 on Bedrock.
2. **Web cutting stays on Sonnet 4.6 on Bedrock,** in dev and in prod.
3. **Every other prod call stays on Bedrock.** The task that allows the key adds a test that holds this, landscape
   classification above all.
4. **The command line and the web may run different models.** The web first gets its own routing file and its own prompt
   pins, and the gate checks both states. That merges before the command line's route moves.
5. **Prod gets its own key,** in its own Claude Console workspace. Its monthly spend limit equals prod's command line
   budget: $100 today, $70 after `v1-e42-t09`. The key lives in `~/.debate-research/prod.env` on the coach's Mac and is
   created only when a route is ready to use it.
6. **Policy version 1.26 says so in one paragraph.** The coach approved its text on 2026-12-24.
7. **AWS is asked once more for the Sonnet 5.5 quota,** in all three regions. If it is granted before a candidate is
   promoted, Bedrock is used for the command line instead of the Claude API, and the web's choice is looked at again.
   *Outcome, read 2026-12-25: AWS closed all three requests and the quota is still 0, so points 1 and 2 stand.*

This does not change [ADR-0005](0005-bedrock-behind-model-router.md): every call still goes through the ModelRouter, and
Bedrock stays the default. A second provider under the same router is what that record allows for.

## Consequences

- **Nothing changes in prod today.** The build tasks are filed as `Blocked`, so no key sits in prod unused.
- **The coach can get a better model without AWS's quota,** and students' sentences stay where nothing is kept.
- **Two states to keep.** A prompt or model change may have to be measured, promoted and deployed separately for the web.
- **Students may get weaker cuts than the coach** until the web can use the same model.
- **AWS's budget alarm does not see Claude API charges.** The tool's own daily and monthly limits do, and the Console limit
  is the second stop.
- **Moving to Bedrock later means recording again.** Its model ids differ, so a report made on the Claude API never matches
  a Bedrock route.
- **A better prompt on Sonnet 4.6 needs none of this.** It can be promoted for the command line and the web together, and
  that is the next step ([runbook](../runbooks/prompt-promotion.md#the-next-card-promotions-in-order)).

## Alternatives considered

- **Bedrock for both.** The simplest result: one file, one set of pins and no policy change. The quota of 0 rules it out
  for now. It is the first choice if AWS grants one.
- **Claude Platform on AWS.** It needs no stored key and bills through AWS. But Anthropic processes the text, so the web
  would need the same policy change as the Claude API, and the account's Marketplace subscription was refused on
  2026-12-11. If the web ever has to leave Bedrock, it is a better way than a key in AWS.
- **The Claude API for web cutting too.** It would keep one state. It would also put a key in AWS and give up "nothing is
  retained" for students' sentences, for a model that has not passed the gate.
- **Both stay on Sonnet 4.6 for good.** Nothing to build, but a candidate that passes could not be used in prod.
- **Dev's key in prod.** One key fewer, but then dev and prod would share one spend limit, and turning off one would turn
  off the other.

## References

- [`v1-e09-t35` session report](../session-reports/v1-e09-t35-prods-provider-for-a-card-prompt-route-decided.md): the
  options, their costs, the rulings, the policy text and the build tasks.
- [ADR-0005](0005-bedrock-behind-model-router.md), which this applies, and
  [ADR-0021](0021-students-cut-a-card-on-the-tub.md) (7), whose point 4 this answers for prod.
- [Promoting a prompt version or a model](../runbooks/prompt-promotion.md) and
  [calling Claude without Bedrock](../runbooks/claude-api-provider.md).
- Anthropic's [storage terms](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data),
  read 2026-12-24.
