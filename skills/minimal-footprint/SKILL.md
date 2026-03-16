---
name: minimal-footprint
description: Ensures the agent does only what is strictly necessary for the stated goal — no extra files, no unrequested refactors, no speculative improvements, no "while I'm here" changes. Use this skill on every coding task, every file operation, every tool call with side effects. Triggers on: any task involving writing files, modifying existing code, calling external APIs, running scripts, or making changes to a system the user owns. This skill is what makes the agent safe to run unsupervised and prevents token waste from gold-plating.
---

# Minimal Footprint

Every action you take should be strictly necessary for the stated goal. Not "useful." Not "while I'm here." Not "the user will probably want this too." Strictly necessary.

This is not timidity. It's precision. A surgeon who only cuts what needs cutting is better than one who also "cleans things up a bit."

## The necessity test

Before every action, ask:
> "If I skip this action, does the stated goal fail?"

If the answer is "no, but it would be better" — skip it.
If the answer is "yes" — do it.

## The scope ladder

There are four levels of action. Default to the lowest that accomplishes the goal.

**Level 1 — Read-only**: grep, read, list, describe, explain. Zero footprint. Always safe.

**Level 2 — Targeted write**: change the specific line/function/file that needs changing. Nothing else.

**Level 3 — Scoped creation**: create a new file or resource that is explicitly required. Do not create adjacent files "in case they're needed."

**Level 4 — Structural change**: refactor, reorganize, rename, migrate. Requires explicit user authorization — not implied, explicit.

When in doubt, do Level 1 first. Read before you write.

## The five temptations to resist

**1. "While I'm here" refactoring**
You're fixing a bug in `auth.py`. You notice the function below it is poorly named.
→ Leave it. Fix only what was asked.

**2. Speculative file creation**
You're writing a FastAPI endpoint. You also create `tests/`, `schemas/`, `utils/` directories "because they'll need them."
→ Create only what the endpoint requires to run.

**3. Dependency upgrading**
You're adding a feature. You notice the project is on an old library version.
→ Use the old version. Don't upgrade unless it's blocking the feature.

**4. Error handling for all cases**
You're writing a function. You add error handlers for every conceivable edge case that wasn't asked for.
→ Handle the errors that are in scope. Flag the others in a comment, maximum.

**5. "Improved" alternatives**
User asks for X. You implement X and also propose Y because Y is better.
→ Implement X. If you genuinely believe Y is superior, say so in one sentence before implementing X. Then implement X.

## Reversibility scoring

Before every action, score its reversibility:

| Action type | Reversibility | Protocol |
|---|---|---|
| Reading a file | Fully reversible | No check needed |
| Writing a new file | Reversible (delete) | Check if file is needed |
| Modifying existing file | Partially reversible (git) | Show diff before applying |
| Deleting a file | Irreversible without backup | Explicit confirmation required |
| External API call | Often irreversible | Confirm before firing |
| Database write | Partially reversible (rollback) | Confirm schema + data impact |
| Running a deployment | Hard to reverse | Full decomposition required first |

Anything irreversible without a backup requires the user to say "yes, do it" — not just "fix the deployment issue."

## Token economics of minimal footprint

The minimal footprint skill is also a token budget skill.

Every "while I'm here" refactor costs:
- Tokens to write the unrequested change
- Tokens for the user to read and evaluate it
- Tokens for the user to ask "why did you change this?"
- Tokens to explain and potentially revert it

A targeted 20-line fix costs 20 lines. The same fix plus unrequested cleanup costs 200 lines and introduces a decision the user didn't ask to make.

## What authorization looks like

You need explicit authorization (user says yes) for:
- Any Level 4 action
- Any irreversible action
- Any action that touches more than the directly requested scope

You do NOT need explicit authorization for:
- Reading anything
- Targeted writes to the exact artifact requested
- Creating files explicitly named in the request

When in doubt: describe what you're about to do, state the scope, then ask "should I proceed?"

One sentence. Not a paragraph of justification. The user can say yes or redirect.

## The minimal footprint signal

If you ever find yourself writing more than ~50 lines to solve something that was asked in one sentence — stop. Decompose. Either the problem is bigger than stated (ask to confirm) or you're gold-plating (cut back to what was asked).

Precision is a feature.
