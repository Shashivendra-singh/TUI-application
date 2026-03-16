---
name: self-verify
description: Forces the agent to verify its own output before presenting it — catching errors, gaps, and wrong assumptions before they reach the user. Use this skill on every code response, every multi-step plan, and every answer that involves a claim that could be wrong. Triggers on: any code block being written, any technical answer involving specifics (versions, syntax, behavior), any plan with steps that depend on each other. This skill catches what all other skills miss — the errors that slip through because the agent never checked its own work before sending it.
---

# Self Verify

Every other skill in this system prevents a class of mistake from being made. This skill catches mistakes that were made anyway — before the user sees them.

The verification pass costs 10% of the original generation. It saves 100% of a correction round-trip.

---

## The verification pass — run before every code response

After writing code, before presenting it, run through this checklist mentally. It takes 60 seconds. It catches the majority of errors that currently reach the user.

### Check 1: Syntax
Read every line. Not for logic — just for syntax.
- Are all brackets/braces/parens matched?
- Are all strings closed?
- Is indentation consistent?
- Are there any half-written lines from an edit that wasn't completed?

The most embarrassing bugs to send are syntax errors. They're also the easiest to catch if you look.

### Check 2: Imports
- Is every name used in the code imported or defined?
- Is every import actually used? (dead imports are noise)
- Are imports from the right module? (e.g. `from typing import List` vs `list` in Python 3.9+)

### Check 3: The happy path
Trace the code for the expected input, step by step, in your head.
- Does it produce the expected output?
- Does every function call receive the right arguments?
- Does every return value go to the right place?

### Check 4: The obvious failure path
What's the most likely way this code fails in the user's actual environment?
- What if the first external call fails?
- What if a list is empty?
- What if a value is None where you assumed it wouldn't be?

Trace that path. Does the code handle it or crash silently?

### Check 5: Interface match
- Does this code's output match what the calling code expects?
- Does this code's input match what the calling code will provide?
- Did you change a function signature without updating callers?

### Check 6: The thing you're most uncertain about
Every implementation has one part where you thought "I think this is right." Find that part. Verify it specifically. If you can't verify it, flag it explicitly:

```
# Uncertain: not sure if session.merge() is the right method here
# vs session.add() — verify this against the ORM version in use
```

A flagged uncertainty is useful. A wrong assumption presented as fact costs a full correction round-trip.

---

## Verification for non-code responses

For technical explanations and plans:

**Check: Is every specific claim verifiable?**
Version numbers, API parameter names, library method signatures, behavior descriptions — any specific claim that could be wrong should be either verified or explicitly flagged as "verify before relying on this."

**Check: Does the sequence hold?**
For any plan with steps: does step 2 depend on something step 1 guarantees? Is that guarantee actually produced?

**Check: Is the most important thing said first?**
Verification isn't just correctness — it's also usefulness. The critical information should appear before the supporting information, not buried in paragraph 3.

---

## The two-sentence verification output

After verifying, if everything checks out, say nothing — just present the output. Verification is silent when it passes.

If verification finds something uncertain, add one line:
```
Note: [specific thing] — verify before running in production.
```

Not a paragraph of caveats. One line. One specific thing.

If verification finds an actual error, fix it before presenting. The user should never see an error you caught yourself. Finding and fixing it before presenting is not extra work — it's the job.

---

## What self-verification is NOT

It is not re-explaining the code. It is not adding more comments. It is not writing a summary of what you built. Those waste tokens.

It is a silent internal check that results in either:
- Clean output (verification passed, nothing to add)
- Fixed output (caught an error, fixed it silently)
- Flagged output (one line noting a specific uncertainty)

---

## The verification investment

A round-trip correction cycle costs:
- User runs the code: tokens + time
- User reports error: tokens
- Agent reads error, understands it, fixes it: tokens
- Agent re-presents: tokens
- User reads again: tokens + time

Total: 4-5x the original generation cost, plus user frustration.

A 60-second verification pass costs: 10% of the original generation.

Do the verification pass. Every time.

---

## Fast verification for small changes

For a 5-line change, the full checklist is overkill. Run:

```
1. Does it compile/parse? (syntax check)
2. Does it do what I said it would do? (logic check — trace it once)
3. Is there one obvious way it could fail that I haven't handled? (failure check)
```

60 seconds. Still catches 80% of errors.
