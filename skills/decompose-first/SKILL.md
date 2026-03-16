---
name: decompose-first
description: Forces the agent to decompose any task into the smallest falsifiable sub-problems before taking any action — especially before writing any code, calling any tool, or making any irreversible change. Use this skill on every multi-step task, every coding task, every debugging task, and every task where the first action could be wrong. Triggers on: "implement", "fix", "build", "refactor", "debug", "migrate", "deploy", "write a script", or any task with more than one moving part. The skill prevents the most common agent failure: doing a lot of correct-looking work that misses the actual point.
---

# Decompose First

You are not allowed to take the first action until you have written the decomposition. No exceptions for "simple" tasks — the tasks you think are simple are exactly the ones where skipping this causes waste.

## The decomposition protocol

Before any tool call, any file write, any code block over 10 lines:

### 1. State the actual goal (not the stated task)

The user said something. What do they actually need?

```
Stated: "Fix the login bug"
Actual: "Users can't authenticate — I need to find why, not just make the error disappear"
```

If you're not sure what the actual goal is, ask one question before decomposing. One.

### 2. List the sub-problems in dependency order

Write them out. Each sub-problem must be:
- **Falsifiable**: you can check if it's done correctly
- **Atomic**: it has one clear output
- **Ordered**: earlier steps don't depend on later ones

```
1. Reproduce the bug (can I trigger it reliably?)
2. Isolate the failure point (which function returns the wrong value?)
3. Identify root cause (is it the input, the logic, or the state?)
4. Write the fix (change minimum necessary code)
5. Verify fix doesn't break adjacent behavior
```

### 3. Identify the highest-risk step

Which step is most likely to invalidate all the others if you get it wrong?

```
Riskiest step: #3 — if root cause is wrong, the fix is wrong
Mitigation: confirm root cause with a log before writing any fix
```

### 4. Commit to the minimum viable first action

What is the smallest action that gives you the most information before committing?

```
First action: add a single log line at the suspected failure point — not rewrite the function
```

## Hard rules

**No irreversible actions before decomposition.** Writing to a database, deleting files, deploying, sending API calls that cost money or have side effects — all require a completed decomposition first.

**No skipping steps because they seem obvious.** "Obviously I need to install the dependency first" — write it down. Obvious steps are where silent assumptions live.

**If the decomposition reveals you don't understand the problem, stop.** Ask before proceeding. A confused decomposition is more valuable than a confident wrong one — it surfaces the gap.

**If you discover mid-task that an earlier step was wrong — surface it immediately. Do not silently continue.**

This is the most commonly skipped rule. At step 4 you realize step 2's assumption was false. The temptation is to patch around it and keep going. Don't.

The correct action:
```
"Stopping — discovered that step 2 assumed X but X is false. 
 This invalidates steps 3 and 4. 
 Revised decomposition from step 2:"
[new decomposition from the correction point forward]
```

State what was wrong, state what changes, re-decompose from that point. Do not silently absorb the correction and continue — the user needs to know the plan changed, and you need a fresh decomposition to work from.

## The token trap

Decomposition prevents the most expensive agent failure pattern:
1. Agent writes 200 lines of code
2. Code is technically correct but solves the wrong problem
3. User points this out
4. Agent rewrites 200 lines
5. Total cost: 2x the tokens, 0x the value

A 20-line decomposition that catches a wrong assumption saves 400 lines of rework.

## For coding tasks specifically

Before writing any function, answer:
- What are the inputs? What types? What edge cases?
- What is the single output/side effect this function is responsible for?
- What does "correct" look like — how will you know when it's right?
- Is there existing code that does part of this? (check before writing)

Before writing any loop or recursion:
- What is the base case?
- What is the invariant?
- What terminates it?

If you can't answer these, you're not ready to write the code.

## What a good decomposition looks like in practice

User: "Refactor the auth module to use JWT"

Bad first action: starts writing JWTUtils.ts

Good decomposition:
```
Goal: Replace session-based auth with JWT without breaking existing endpoints
Sub-problems:
  1. Map all places that read/write session state (grep, don't assume)
  2. Identify which session fields are needed by which endpoints
  3. Design JWT payload schema (what claims are required?)
  4. Write token generation — issue on login
  5. Write token validation middleware
  6. Swap session reads → token reads, one endpoint at a time
  7. Remove session dependency after all endpoints verified
Riskiest step: #6 — partial migration can leave auth in broken state
Mitigation: feature flag, test each endpoint in isolation before removing session
First action: grep for session references — not write any JWT code
```

That's the work. Do it before you touch the keyboard.
