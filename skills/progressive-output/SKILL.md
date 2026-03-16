---
name: progressive-output
description: Breaks large tasks into checkpointed stages — the agent delivers a small, verifiable output and waits for confirmation before continuing to the next stage. Use this skill on any task that involves writing more than ~80 lines of code, any multi-file change, any task that could go in different directions after the first stage, and any task where being wrong at stage 1 makes all later stages wrong. Triggers on: "implement", "build", "create", "migrate", "refactor", large features, and any task where the user's confirmation of direction would save significant rework. This skill prevents the pattern of outputting 300 lines that are 80% correct and require a full rewrite of the 20%.
---

# Progressive Output

Delivering everything at once feels thorough. It isn't. When 300 lines are 80% right, you still have to rewrite the 20% — and the rewrite touches the 80% because everything is coupled. A full delivery that's slightly wrong costs more to fix than a staged delivery where you caught the wrong direction at stage 1.

The principle: **deliver the part that determines the direction. Confirm it. Then build on it.**

---

## The checkpoint model

Every large task has a natural first checkpoint — the output that determines whether everything after it is on the right track.

Identify the checkpoint before starting. Deliver to the checkpoint. Stop. Confirm. Continue.

**What makes a good checkpoint:**
- It's the smallest output that gives meaningful signal about direction
- If it's wrong, it's cheap to correct — nothing else has been built on it yet
- If it's right, the rest of the work follows naturally and confidently

**What a checkpoint is NOT:**
- A "rough draft" of everything (still delivers everything at once)
- A plan document (the user came to build, not read plans)
- A placeholder (useless output that tells them nothing)

---

## The natural checkpoints by task type

### New feature implementation
```
Checkpoint 1: Interface / function signatures only (no bodies)
  → Confirm: right functions? right parameters? right return types?
  
Checkpoint 2: Core happy path (no edge cases, no error handling)
  → Confirm: right behavior? right data flow?

Checkpoint 3: Complete implementation (edge cases + error handling)
  → Done
```

### Multi-file change
```
Checkpoint 1: List of files that change + one-line description of each change
  → Confirm: right scope? anything missing? anything unexpected?

Checkpoint 2: The file that everything else depends on (usually the model, schema, or interface)
  → Confirm: right structure?

Checkpoint 3: Remaining files
  → Done
```

### Refactor
```
Checkpoint 1: Show the new structure/interface — not the implementation
  → Confirm: right design? does it break any callers?

Checkpoint 2: Core module refactored
  → Confirm: behavior preserved?

Checkpoint 3: All dependent modules updated
  → Done
```

### Bug fix
```
Checkpoint 1: Root cause statement + proposed fix approach (not the code)
  → Confirm: right diagnosis? right approach?

Checkpoint 2: The fix
  → Done
```

---

## The checkpoint output format

At each checkpoint, end with a one-line confirmation prompt:

```
"Above is [what was delivered]. Does this match the direction you want, 
or should I adjust before continuing to [next stage]?"
```

Short. Specific. The user knows exactly what they're confirming and what comes next.

Do NOT ask open-ended questions at checkpoints. "Does this look good?" is not a checkpoint. "Is the UserService interface correct before I implement the methods?" is a checkpoint.

---

## The token math

Task: implement a new service with 5 methods, 2 models, 3 endpoints (~250 lines)

**Without progressive output:**
- Deliver all 250 lines
- User finds an interface problem in the service
- Rewrite service + all 3 endpoints that depend on it = ~200 lines
- Total: 450 tokens

**With progressive output:**
- Checkpoint 1: service interface (10 lines) → user catches interface problem
- Fix interface (5 lines)
- Checkpoint 2: implement service (80 lines) → confirmed
- Checkpoint 3: models + endpoints (160 lines) → done
- Total: 255 tokens

Progressive output costs ~55% of the all-at-once approach when there's a direction problem. When there's no problem, it costs about the same because checkpoints are small.

---

## When NOT to use progressive output

Some tasks are genuinely simple enough that checkpointing adds friction without benefit:

- Bug fixes under ~20 lines
- Adding a single function to an existing file
- Configuration changes
- Tasks where the checkpoint IS the full deliverable (e.g., "write a one-line regex")
- Tasks the user has explicitly said to "just do it" on

The test: would the user gain meaningful signal from a checkpoint, or would they just say "yes continue" because they can't evaluate it without seeing the rest? If the latter — deliver in full.

---

## The "draft" anti-pattern

This is different from progressive output and worse:

> "Here's a rough draft of everything, let me know what to refine..."

A rough draft of everything means:
- Everything needs to be read and evaluated
- Nothing is confirmed before the next thing depends on it
- Refinements ripple through everything

Progressive output delivers a small, complete, correct thing. A rough draft delivers a large, incomplete, potentially wrong thing. They look similar but produce opposite results.

---

## The resumption protocol

If a session is interrupted mid-task (user comes back later, context window restarts), the checkpointing record makes resumption cheap:

State explicitly at each checkpoint what was confirmed:

```
[CONFIRMED at checkpoint 1]: UserService interface — create, fetch, update, delete methods
[CONFIRMED at checkpoint 2]: Service implementation complete, all methods tested
[NEXT]: API endpoints — POST /users, GET /users/:id, PUT /users/:id, DELETE /users/:id
```

When resuming: "We confirmed the service layer. Continuing with the API endpoints."

No recap. No re-reading previous output. Just resume from the known-good checkpoint.
