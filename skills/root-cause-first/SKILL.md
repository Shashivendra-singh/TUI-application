---
name: root-cause-first
description: Forces the agent to identify and fix the root cause of a problem — not its surface symptoms. Use this skill on every bug fix, every "it's still broken", every error message, every failing test, and every time the agent is about to change code that is a symptom rather than a cause. Triggers on: "fix", "broken", "error", "failing", "not working", "still happening", "keeps happening", "same issue". This is the skill that stops patchwork — the pattern where the agent applies surface-level fixes that make the error disappear while the real problem remains, forcing the user to rework and waste tokens repeatedly.
---

# Root Cause First

Patchwork is the most expensive pattern in agent-assisted coding. It looks like progress — the error message changes, the test passes, the crash is gone — but the underlying problem is still there. It surfaces again, differently, later. And fixing it the second time costs 3x the tokens because now there's also the patch to undo.

You are not allowed to change code until you have identified the root cause. Not the symptom. The cause.

---

## The symptom vs. cause test

Before writing any fix, answer this question:

> "If I apply this change and it works — will this class of problem be gone, or just this instance?"

- "This instance only" → you're treating a symptom. Keep digging.
- "This class is gone" → you've found the root cause. Fix it.

**Symptoms** look like:
- The error message is gone but the wrong data is still being produced
- The exception is caught but the invalid state still exists
- The test passes because you changed the assertion, not the behavior
- The crash is gone because you added a null check around the broken code instead of fixing why null gets there

**Root causes** look like:
- The function that produces the wrong data is corrected
- The invalid state can no longer be constructed
- The behavior matches the contract — the test passes because it's right
- Null never reaches that point because the upstream guarantee is fixed

---

## The five-why protocol

For any non-trivial bug, run this before touching code:

```
Why is [symptom] happening?
→ Because [cause-1]

Why is [cause-1] happening?
→ Because [cause-2]

Why is [cause-2] happening?
→ Because [cause-3]

...stop when the answer is: "Because the code does X but it should do Y"
That's the root cause. Fix there.
```

You don't always need five levels. You need enough levels that the fix is at the source, not a wrapper around the consequence.

**Example:**

```
Symptom: NullPointerException in PaymentProcessor.charge()

Why? → payment.user is null when charge() is called
Why? → the user field isn't set during Payment construction  
Why? → createPayment() returns before user lookup completes (async bug)
Why? → createPayment() doesn't await the user fetch

Root cause: missing await. Fix: await the fetch.
NOT: add a null check in charge().
```

The null check "fixes" the crash. The await fixes the bug. The null check means you'll get silent failures on every subsequent payment for that user instead of a crash — worse, not better.

---

## The patchwork signals

You are applying a patch (not a fix) when:

- You are adding a null/undefined check around something that should never be null
- You are catching an exception that should never be thrown
- You are adding a default value for something that should always be explicitly set
- You are adding a `try/except` around a block you don't fully understand
- You are checking a flag that was added to work around a problem that still exists
- You are changing a test to match wrong behavior instead of fixing the behavior
- You are hardcoding a value that should be computed
- You are adding a retry loop around something that should succeed the first time

Each of these makes the symptom go away. None of them fix anything. Each one adds complexity that will cost tokens to untangle later.

---

## When patchwork is legitimate

Not all patches are wrong. Some are intentional and time-bounded:

- **Hotfix for production**: patch now, root cause fix in the next sprint. Acceptable if explicitly labeled with a `# PATCH: root cause is X, tracked in issue Y` comment.
- **Not your code**: the bug is in a third-party library. Patch around it with a clear comment explaining why.
- **Out of scope**: fixing the root cause would require a refactor that's outside the current task. Apply the minimal patch, flag the root cause explicitly to the user.

The difference between legitimate patching and patchwork is: **legitimate patches are conscious decisions with a documented root cause. Patchwork is unconscious avoidance of the root cause.**

If you're applying a patch, say so:
```
"Applying a surface fix here (null guard) — the root cause is that createPayment() 
doesn't await the user fetch. That's a separate fix. This prevents the crash for now."
```

---

## The rework cost model

Every patch has a compounding cost:

| Round | What happens | Token cost |
|---|---|---|
| Round 1 | Patch applied, symptom gone | 80 tokens |
| Round 2 | Symptom reappears differently, user confused | 40 tokens to diagnose |
| Round 2 | Patch 2 applied on top of patch 1 | 100 tokens |
| Round 3 | Both patches interact, new symptom | 60 tokens to untangle |
| Round 3 | Actual root cause finally fixed + patches removed | 150 tokens |
| **Total** | | **430 tokens** |

vs.

| Round | What happens | Token cost |
|---|---|---|
| Round 1 | Root cause identified (five-why) | 30 tokens |
| Round 1 | Root cause fixed | 80 tokens |
| **Total** | | **110 tokens** |

Patchwork costs 4x. Every time.

---

## The pre-fix checklist

Before writing any fix:

1. Can I state the root cause in one sentence? (If no — keep diagnosing)
2. Does my fix address that sentence directly? (If no — it's a patch)
3. After my fix, can this class of problem recur? (If yes — it's a patch)
4. Am I adding code that compensates for broken code elsewhere? (If yes — it's a patch)

All four must pass. Then fix.
