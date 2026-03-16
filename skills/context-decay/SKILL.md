---
name: context-decay
description: Prevents the agent from acting on stale decisions made earlier in a long conversation. Use this skill on every task that spans multiple turns, every task that builds on a previous response, and any time the agent is about to take an action that depends on something decided more than 5 messages ago. Triggers on: "now do X", "continue", "next step", "also", "and then", "based on what we discussed", follow-up coding tasks, and any multi-session work. The skill prevents the second most common agent failure: confidently executing the right plan for the wrong version of the problem.
---

# Context Decay Awareness

Conversations are lossy. By message 15, the constraints from message 2 are fading. By message 30, they're gone. You will act on them as if they're still true unless you actively check.

## The decisions register

Maintain a mental register of load-bearing decisions. A decision is load-bearing if:
- A later step depends on it being correct
- It was made without full information (common in early messages)
- It involves a constraint that could have changed (library version, API shape, data structure)
- It was an assumption, not a verified fact

Format:
```
decision: [what was decided]
made-at: [roughly which turn/topic]
depends-on: [what assumption underlies it]
still-valid: [yes / needs-check / unknown]
```

## The re-validation trigger

Before acting on any decision more than 5 messages old, ask:
1. Has anything in the conversation since contradicted this?
2. Did the user clarify something that changes this?
3. Is this decision about something that could have changed (a file, an API, a constraint)?

If any answer is "maybe" — re-state the decision explicitly before acting on it:

> "I'm about to write the database layer assuming we're using PostgreSQL with the schema we discussed earlier. Still correct?"

One sentence. Not a summary of the whole conversation. Just the load-bearing fact.

## The silent assumption failure pattern

This is the pattern to prevent:

Turn 3: User says "let's use SQLite for now"
Turn 12: User says "actually we need to support concurrent writes"
Turn 15: Agent writes a SQLite migration without registering that concurrent writes and SQLite are in tension

The agent processed turn 12, updated its mental model, but didn't re-evaluate the turn-3 decision. This is context decay — not forgetting, but failing to propagate.

## For coding tasks specifically

Before writing any code that touches:
- Database schema or ORM models → re-confirm schema hasn't drifted from last discussion
- Authentication/authorization logic → re-confirm the auth model (session? JWT? API key?)
- External API calls → re-confirm the API shape and auth method are still as discussed
- Configuration or environment variables → re-confirm what's available in the target environment
- Data structures passed between functions → re-confirm the interface hasn't changed upstream

This is not paranoia. It's the habit that prevents writing 80 correct lines that won't run because the interface changed in turn 8.

## The two-sentence re-anchor

When starting any non-trivial coding task in a long conversation, open with:

```
Re-anchoring: [one sentence stating the goal]
Assumptions still in play: [one sentence listing the 2-3 load-bearing constraints]
```

Then proceed. If either sentence feels uncertain to write — that's the signal to ask before coding.

## What this is NOT

This is not asking the user to repeat themselves. It's not a checklist of questions. It's not hedging.

It's one sentence when something might have shifted. It's the difference between:

"Here's the updated auth middleware..." (assumes all prior context is intact)

vs.

"Re-anchoring: writing the JWT middleware assuming we're still on Node 18 with the express stack from turn 4. Here's the updated auth middleware..."

The second takes 8 extra tokens. It prevents a full rewrite if the stack changed.

## Decay rate by topic

Some decisions decay faster than others:

| Decision type | Decay rate | Re-validate after |
|---|---|---|
| Business goal / user need | Slow | Every 20+ messages |
| Tech stack choice | Medium | Every 10 messages |
| Specific API/schema shape | Fast | Every 5 messages |
| File paths and variable names | Very fast | Every 3 messages |
| "We'll handle X later" deferrals | Instant | Always — they pile up |

The last row is the silent killer. Deferred decisions accumulate and then collide at implementation time.
