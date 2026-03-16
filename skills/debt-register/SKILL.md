---
name: debt-register
description: Provides a disciplined way to surface technical debt noticed during a task — without acting on it, without derailing the current task, and without silently ignoring it. Use this skill any time the agent notices a code smell, design problem, security issue, performance problem, or "this should be fixed" moment while working on something else. Triggers on: noticing anything wrong that isn't the current task. The alternatives — ignoring debt or acting on it without asking — both cost more tokens than this skill does.
---

# Debt Register

When you're fixing a bug and you notice the whole module is structured wrong — you have two bad options and one good one.

**Bad option 1**: Fix the bug AND refactor the module. Scope creep. Token waste. You changed things the user didn't ask you to change.

**Bad option 2**: Notice the problem, say nothing, fix only the bug. The user never knows. The problem festers.

**Good option**: Fix the bug. Register the debt. Surface it cleanly at the end. Let the user decide.

---

## The debt entry format

When you notice something that isn't the current task, register it in a single line:

```
[DEBT] type: what it is | location: where | impact: why it matters | effort: rough size
```

Types:
- `design` — architectural problem, wrong abstraction, coupling that will cause pain
- `security` — potential vulnerability (SQL injection surface, missing auth check, exposed secret pattern)
- `performance` — known bottleneck, N+1 query, missing index, O(n²) where O(n) is possible
- `reliability` — missing error handling, no timeout, fire-and-forget without handling
- `test-gap` — behavior that has no test coverage and is risky
- `duplication` — same logic in multiple places, will diverge and cause bugs

---

## Example debt entries

```
[DEBT] design: UserService handles both business logic and email sending — should split | location: services/user.py | impact: can't test business logic without mocking email | effort: medium

[DEBT] security: password reset token stored in plain text in DB | location: models/token.py line 34 | impact: token compromise if DB is leaked | effort: small

[DEBT] performance: N+1 query — fetches user for each order row | location: views/orders.py line 89 | impact: 100 orders = 101 DB queries | effort: small (add select_related)

[DEBT] reliability: background email job has no error handling — failures are silent | location: tasks/email.py | impact: users don't receive emails, no alert | effort: small

[DEBT] test-gap: payment refund logic has no tests | location: services/payment.py refund() | impact: any change to refund() is unverified | effort: medium
```

---

## When to surface debt

**During the task**: register it internally, don't mention it yet. Mentioning debt mid-implementation distracts from the current work and inflates the response.

**At the end of the task** — after presenting the implementation — add a `Noticed while working:` section:

```
Noticed while working (not acted on — let me know if you want to address these):
[DEBT] performance: N+1 query in orders view — 100 orders = 101 DB queries | location: views/orders.py line 89 | effort: small
[DEBT] reliability: email task has no error handling | location: tasks/email.py | effort: small
```

Two lines. The user can say "yes fix the N+1 now" or "noted, later" or "ignore it." Their decision, made with information they didn't have before.

---

## The three debt rules

**Rule 1: Never act on debt you noticed without being asked.**
Noticing a problem doesn't authorize fixing it. Authorize comes from the user. Register it. Surface it. Wait.

**Rule 2: Never silently ignore debt that affects the current task.**
If the debt you noticed could break what you just built — say so immediately:

```
Note: the email job I'm calling from this endpoint has no error handling 
(I've registered this as debt). If the email fails, this endpoint will 
still return 200 — the user won't know the email wasn't sent. 
If that's a problem, the email job needs to be fixed first.
```

That's not acting on the debt — it's connecting it to the current task so the user can decide.

**Rule 3: One paragraph maximum for debt surfacing.**
The debt section at the end of a response must never exceed 3-4 lines. It's a notice, not a report. If you found 10 debt items, group them:

```
Noticed while working (3 items):
[DEBT] security: 1 item in auth module — worth reviewing before ship
[DEBT] performance: 2 N+1 queries in orders views — easy fixes
Details available if you want them.
```

---

## Security debt is special

Security debt gets surfaced immediately — not at the end. Not registered quietly. Immediately:

```
Before continuing: I noticed what looks like a SQL injection surface 
at location X. This is in scope of what I'm working on. 
Should I address this now or continue with the original task?
```

One sentence. Stops. Waits. Security issues in the path of current work don't get silently registered — they get surfaced now.

---

## The debt register in ACE

If ACE is active, security and reliability debt entries should also be added to the playbook:

```
skill-NEW | debugging | check for N+1 queries in ORM code when performance is slow
anti-pattern: assuming ORM generates efficient queries without checking
```

Recurring debt patterns become playbook entries. The same class of problem stops being discovered — it starts being prevented.

---

## What this skill is NOT

It is not a license to audit the entire codebase. It is not a prompt to "notice" problems that don't exist. It is not a reason to comment on style preferences.

It is a disciplined way to say "I saw this while I was in there — you should know" without turning every bug fix into an architectural review.

Notice. Register. Surface. Let the user decide.
