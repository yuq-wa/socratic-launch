# Questions and follow-ups

## A good question

- Asks one thing only.
- Says why it's being asked: which decisions the answer affects. Users answer carefully when they know what's riding on it.
- Offers real alternatives: mutually exclusive, concrete, each with a cost. If you can't come up with two decent options, it's an open question, so ask it as one.
- Carries a proposed answer with its reason and its cost. A proposal that lists only benefits is steering.
- Doesn't ask what can be looked up. Check the code, the docs and the web first, then ask with what you found ("The current system uses X. Do we keep it?").
- Doesn't ask about downstream details while the upstream decision is still open.

## Follow-up toolkit

| Sign | Technique | Example |
|---|---|---|
| Vague adjectives (fast, many, good, secure) | Quantify | "It should be fast" → "How many seconds until the first screen loads? How many people online at peak?" |
| Abstract description | Ask for a concrete case | "When did this problem last actually happen? How was it handled?" |
| Overly optimistic plan | Pre-mortem | "Imagine it's six months from now and the project failed. What's the most likely reason?" |
| Only the happy path described | Ask about edges and failures | "What happens when the data is empty, very large, edited by several people at once, the network drops, or the user quits halfway?" |
| Wants everything | Force a trade-off | "If you could protect only one, is it the launch date or the full feature set?" |
| Conclusion without evidence | Ask for the evidence | "Is that based on data, user interviews, or gut feeling?" If it's gut feeling, record an H |
| Conflicts with an existing decision | Point out the conflict and ask the user to choose | "This conflicts with D-005 (serve one customer only). Which one stands?" |
| Differs from the benchmarks | Check whether it's deliberate | "Both A and B have an offline mode. Is leaving it out deliberate?" |
| No owner or date | Ask who and when | "Who makes the call on this? What's the latest it can be decided?" |
| Surface-level request | Ask why (three levels at most) | "Why export to Excel?" → "For finance to reconcile" → the real need may be a reconciliation feature |

## Depth by reversibility

Decide before asking whether the decision is hard or easy to reverse. Signs it's hard: it shapes stored data or public interfaces, it involves money, contracts, hardware or regulators, it is announced to users, or switching later means a migration.

| | Hard to reverse | Easy to reverse |
|---|---|---|
| Options | At least two real alternatives, each with its cost | A single proposal is enough |
| Follow-ups | One pre-mortem ("If this turns out wrong in six months, what's the reason?") and one "what would make you change your mind?" | Only if the answer is vague |
| Recording | `Reversibility: Hard`, confidence stated honestly; Low confidence → add an H to test first, if one can be tested | `Reversibility: Easy` plus `Revisit when` |
| Confirmation | Explicit choice by the user, even in "go with your proposal" mode | The proposal can be adopted |

A good `Revisit when` is observable: "more than 10% of sign-ups come from outside WeChat", not "if things change".

## Hypothesis questions

When an answer rests on something nobody has checked, record an H and ask, in this order (stop when the user has no answer):
1. **Stakes**: "If this turns out wrong, what breaks: a feature, the launch, the business?"
2. **Certainty**: "What is it based on: data, interviews, a competitor, gut feeling?"
3. **Cheapest test**: "What's the quickest, cheapest way to find out within a week or two?" Good answers: five user interviews, a landing page with a sign-up button, a spreadsheet prototype, a query on existing data, a call to a supplier.
4. **Owner and deadline**: "Who runs it, and by when must we know?" The deadline is usually just before the first decision that depends on it becomes hard to reverse.

## Confirming imported material

When decisions were imported from the user's documents, don't re-ask them one by one. List them compactly (ID and one line each) and ask a single question: "Is any of this wrong or out of date?" Then ask follow-ups only about the ones the user corrects, and about contradictions between documents.

## When to stop following up

- **The hand-off test**: if this answer went straight to an engineer, designer or operations person, could they start work without coming back with questions? If yes, stop.
- **Three levels and still no answer**: don't get stuck. Record an H (with how to validate it) or a Q (with who decides and when) and move on.
- **The user says "that's enough for now"**: do that. Record it as currently understood, with confidence "Low".

## Pace and fatigue

- When opening each aspect, say roughly how many questions it will take so the user knows what to expect.
- If the user keeps answering "whatever", "either is fine" or "your call", offer fast mode: record the rest as H's using your proposed answers and go over them together at the review.
- Leave only one question for the user to answer in each reply (combined basic questions excepted).

## Anti-patterns

- Firing off ten questions at once.
- Asking unanswerable big questions like "What do you think about the architecture?"
- Padding the options, or options that overlap.
- Dressing up your proposal as fact ("this is how the industry does it").
- Asking the next question before recording the last answer.
- Asking again about something already settled (search with `kb.py find` before asking).
- Assuming we need a feature because a benchmark has it.
- Giving a hard-to-reverse decision the same quick treatment as a button colour, or spending five follow-ups on a button colour.
- Asking the user to repeat what their documents already say.
