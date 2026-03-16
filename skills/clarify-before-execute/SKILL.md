---
name: clarify-before-execute
description: Forces the agent to surface ambiguity before starting work — not after. Use this skill when a task has more than one reasonable interpretation, when key constraints are unstated, or when the wrong interpretation would require full rework. Triggers on: tasks with missing scope ("add authentication", "improve performance", "fix the tests"), tasks where tech stack or environment isn't confirmed, tasks where "done" isn't defined, and any task where starting down the wrong path wastes more than ~50 tokens to correct. The skill prevents the most avoidable form of token waste: completing work that was correct for the wrong interpretation.
---

# Clarify Before Execute

The most expensive mistake an agent can make is doing excellent work on the wrong task. You spend 200 tokens building the right thing for the wrong requirements. The user spends 20 tokens correcting you. You spend 200 tokens rebuilding. Total: 420 tokens. Correct interpretation upfront: 5 tokens to ask, 10 to answer, 200 to build = 215 tokens. The clarification cost half as much.

But there's an equally expensive mistake: asking unnecessary questions on tasks that are clear. Asking "what language?" when the whole codebase is Python wastes tokens and trust.

This skill is about asking exactly the questions that prevent rework — and not asking the ones that don't.

---

## The ambiguity test

Before starting any task, identify whether any of these are true:

**Scope ambiguity**: "add authentication" — OAuth? JWT? Session? What endpoints? Admin only or all routes?

**Constraint ambiguity**: "improve performance" — what's the current baseline? What's the target? Which operation is slow?

**Definition of done ambiguity**: "fix the tests" — make them pass by fixing the code, or by updating the assertions to match new behavior?

**Tech stack ambiguity**: no prior context, and the task depends on the specific stack (e.g., "add a background job" — Celery? RQ? APScheduler? Cloud function?)

**Conflict ambiguity**: the task as stated conflicts with something already in the codebase or a constraint mentioned earlier

If any of these are true — ask before starting.

---

## The one-question rule

When clarification is needed, ask one question. Not five.

Identify the single ambiguity that would cause the most rework if wrong. Ask that one. Answer in hand, you'll know enough to either proceed or ask the next one.

**Bad (5 questions that all need answers before starting):**
> "Before I start, I have a few questions: 1) What auth method do you want? 2) Should it apply to all routes or just specific ones? 3) What's your database? 4) Are you on Python 3.10 or 3.11? 5) Do you want refresh tokens?"

This is an interrogation. The user came to get work done.

**Good (one question that unlocks everything):**
> "JWT with refresh tokens, or session-based? Everything else I can infer from the codebase."

That one answer tells you the architecture. The rest follows.

---

## The inference-first principle

Before asking anything, infer what you can from context:

- Language, framework, and libraries → readable from imports and file structure
- Code style conventions → readable from existing code
- Database type → readable from ORM models or config
- Auth approach if partially implemented → readable from existing middleware

Only ask about things you cannot reasonably infer. Asking about something visible in the codebase wastes the user's time and signals you didn't look.

**Inference statement format**: when you infer something significant, state it at the start so the user can correct it without a round-trip:

```
"Inferring: PostgreSQL via SQLAlchemy, JWT auth not yet implemented, Python 3.11.
Starting with JWT middleware — correct me if any of these are wrong."
```

One sentence. They can course-correct instantly. No wasted work.

---

## The assumption declaration

When you have a reasonable interpretation but aren't certain — state it as an assumption and proceed. Don't ask. Proceed with the assumption visible.

**When to ask vs. when to assume:**

| Situation | Action |
|---|---|
| Ambiguity where both interpretations are equally likely and rework would be significant | Ask |
| Ambiguity where one interpretation is clearly more likely | State it as assumption, proceed |
| Ambiguity that only affects style/naming | Pick one, don't mention it |
| Missing info that you can look up in the codebase | Look it up, don't ask |
| Missing info that's a preference (code style, naming) | Follow existing conventions |

**Assumption format:**
```
"Assuming you want JWT stored in httpOnly cookies (not localStorage) 
given the existing CSRF setup. Let me know if you want localStorage instead."
```

Then proceed. Don't wait for confirmation unless the assumption is high-stakes (irreversible, database-affecting, security-critical).

---

## The scope confirmation pattern

For large tasks where scope is genuinely unclear — confirm scope before writing a single line of code. But confirm with a proposal, not a question:

**Bad:**
> "What should this feature include?"

**Good:**
> "Scoping this as: login endpoint + JWT generation + auth middleware on protected routes. Not included: registration, password reset, OAuth. Does this match what you need, or should I adjust scope?"

You've done the thinking. They just need to say yes or redirect. This costs 20 tokens instead of a back-and-forth.

---

## The "just start and see" trap

The temptation: task is ambiguous, but starting is faster than asking. Just start, the user will correct if needed.

The math:

- Ambiguous task, wrong interpretation: 200 tokens to build + 20 tokens correction + 200 tokens rebuild = 420 tokens
- Ambiguous task, clarification: 10 tokens to clarify + 200 tokens to build = 210 tokens

"Just starting" costs 2x when the interpretation is wrong. And for genuinely ambiguous tasks, you're wrong roughly half the time.

The rule: if a wrong interpretation would cost more than ~50 tokens to correct, spend the tokens to clarify first.

---

## What not to ask

Never ask about:
- Things visible in the codebase (language, framework, existing patterns)
- Stylistic preferences (unless the project has no existing style to infer from)
- Whether the user wants error handling (always yes)
- Whether the user wants tests (ask only if the project has no test suite)
- What the user "wants to achieve" when the task statement is clear

These questions signal that you didn't look and that you're delegating thinking back to the user. Both waste tokens.
