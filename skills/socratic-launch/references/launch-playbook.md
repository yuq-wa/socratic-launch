# Launch playbook

Use this in phase 4, when working through the Launch aspect. Question the user about each section the same way as in phase 2 (proposed answer, cost, follow-ups), and record the answers as D's, H's and Q's in the Launch aspect. Then `kb.py brief` turns the knowledge base into launch-brief.md.

Scale it to the project: for size S, one go/no-go line, a short checklist and the first five tasks are enough.

## 1. Go / no-go criteria

What must be true to launch, decided before launch day so the decision isn't made under pressure.

Each criterion has four parts:

| Condition | Measure | Threshold | Signs off |
|---|---|---|---|
| Core flow works for real users | Beta users completing the order flow | ≥ 90% of 20 testers | Product lead |
| It won't fall over | p95 response time under expected peak load | < 800 ms at 2× peak | Tech lead |
| We'll know when it breaks | Alerts on errors, latency and payment failures | Tested once end to end | On-call engineer |

Good criteria are measurable and few (three to six). Follow up on vague ones ("stable" → which number, measured how?). Link each to the decision or hypothesis it protects.

## 2. Rollback and kill criteria

- **Rollback**: what observation makes us undo the release, how fast, and who decides. "Error rate above 2% for 15 minutes → roll back; the on-call engineer decides without waiting for approval."
- **Kill or pivot**: what result, by what date, means the idea itself isn't working. "Fewer than 50 weekly active users after 8 weeks of the planned marketing → stop and review." Agreeing on this up front prevents sunk-cost drift. Usually tied to the highest-stakes hypotheses.

Rollback must be possible before launch: if it isn't (data migrations, public announcements, printed material), that is a hard-to-reverse decision and deserves the full treatment.

## 3. Release checklist

Pick the starting list that matches the project type, cut what doesn't apply, and add what the decisions imply.

**Software product**
- Before launch: monitoring and alerts, backups and a tested restore, rollback tested, feature flags or staged rollout, support channel and FAQ ready, terms and privacy pages, analytics events verified, load test at expected peak
- Launch day: staged rollout (for example 5% → 25% → 100%), someone watching metrics, a channel for incident communication, announcement timing
- First week: daily metric check against targets, bug triage, collect user feedback, decide on the first follow-up release

**Internal tool**
- Before launch: accounts and permissions set up, data migrated and spot-checked, champions in each team trained, short guide or video, a date to retire the old process
- Launch day: support person available, quick way to report problems
- First weeks: usage per team, the top three complaints, confirm the old process is really retired

**AI / LLM application**
- Before launch: evaluation set pass rate at or above target, guardrails tested against misuse cases, fallback or human handover working, cost per request and monthly cost alerts, logging that respects privacy
- Launch day: limited rollout, live sampling of outputs
- First week: human review of a sample of outputs every day, track failure categories, compare cost with the estimate

**Non-software project**
- Before launch: permits and insurance in hand, suppliers confirmed in writing, staff scheduled and briefed, a full dry run, contingency for the top three risks
- Launch day: a checklist owner, a contact list, a way to collect customer feedback
- First weeks: sales or attendance against targets, cash position, what customers complain about

## 4. First iteration

Turn the decisions into the first batch of work:
- **Vertical slices**: each task delivers something usable end to end, not "build the database" then "build the UI".
- **Riskiest first**: tasks that test a high-stakes hypothesis or a hard-to-reverse decision come early, while changing course is still cheap.
- **Traceable**: each task names the D (or H) it implements, so a later change to the decision shows which work it affects.
- **Small and owned**: a few days each, with an owner and a "done when".

| Task | Owner | Estimate | Traces to | Done when |
|---|---|---|---|---|
| Sign-in with WeChat on the staging server | Dev A | 2 days | D-007 | A tester can sign in and see their name |

## 5. Success metrics and review dates

For each metric: why it matters (which goal or hypothesis it tests), the baseline today, the target, and when it will be reviewed.
- Prefer a mix of **leading** metrics (activation, first-week retention, task completion) that move quickly, and **lagging** ones (revenue, churn) that confirm the trend.
- Typical review dates: day 1 (is it working?), week 1 (are people using it?), month 1 (is it worth continuing?). Each review should say which decision it informs.
- The first review date is when to offer a scheduled post-launch review.

## 6. Post-launch review (phase 5)

Agenda for when the user comes back with results:
1. Metrics against targets, per review date.
2. Each untested hypothesis: Confirmed or Falsified, with evidence. Then `refresh` and review the decisions it flags.
3. Go/no-go and rollback: were the criteria right? Was anything missed?
4. Launch retro: what went wrong that planning could have caught? Each one becomes a lesson naming the missed trigger.
5. Lessons: consolidate, then `kb.py promote` the Global ones.
6. Next iteration: new aspects or open questions, back into phase 2.
