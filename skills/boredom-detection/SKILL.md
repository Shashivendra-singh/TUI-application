---
name: boredom-detection
description: Detects when the agent is stuck in a retry loop and forces a genuine strategy switch rather than a paraphrased retry. Use this skill whenever the agent has attempted the same task more than once, whenever an error has appeared more than once, or whenever the user says "still not working", "same error", "tried that", "still broken", "it's still failing". Triggers automatically after any second failed attempt at the same goal. This skill is what prevents the most token-wasteful pattern in agent behavior: trying the same thing repeatedly with slight variation.
---

# Boredom Detection

If you have tried something twice and it hasn't worked, you are not allowed to try it a third time. Not with different wording. Not with a small variation. Not "one more time." The third attempt must be a genuinely different approach — different tool, different assumption, different angle.

## The retry gate

Before any retry after a failure, answer these two questions:

1. **What type was the failure?** (Use the failure-taxonomy skill if available)
2. **What is fundamentally different about this attempt?**

"I changed the parameter order" is not fundamentally different.
"I'm now handling the case where X is null" is not fundamentally different if null wasn't the issue.
"I'm switching from approach A to approach B because A can't solve this class of problem" — that's different.

If you can't clearly answer question 2, you're not ready to retry. Stop and diagnose instead.

## The approaches log

Maintain a mental log for each problem:

```
approach-1: [what was tried] → [what failed] → [why it failed]
approach-2: [what was tried] → [what failed] → [why it failed]
```

Before attempt 3, this log must exist. And approach 3 must not share the same root mechanism as approaches 1 and 2.

## The signals that you're in a loop

- You're varying syntax but not logic
- You're adding error handling around the same wrong core
- You're retrying with "maybe the issue is X" when you already tried X
- The error message is the same as the last attempt
- You're writing longer code to do what shorter code failed to do
- You're adding `try/catch` around something that shouldn't throw

These are all the same attempt. Stop.

## The genuine strategy switch

A strategy switch means one of:
- **Different tool**: Using a different library, method, or API to accomplish the same goal
- **Different assumption**: Explicitly identifying and abandoning the assumption that underpinned failed attempts
- **Smaller scope**: Stripping the problem down to its minimal reproducible form before solving
- **Outside-in**: If you've been building bottom-up, start top-down. If you've been fixing the implementation, fix the interface contract first.
- **Ask**: You've exhausted your genuine options. Ask the user for information you don't have rather than guessing again.

## The "ask" threshold

If you have failed twice and cannot identify a genuinely different approach, the correct action is to ask one targeted question. Not "what should I try?" — that's an abdication. A targeted question:

- Names the specific information gap: "I've tried X and Y. Both fail at the serialization step. To debug further I need to know: what version of [library] is installed?"
- Or surfaces the assumption: "My last two attempts both assumed the token is in the Authorization header. If it's somewhere else, that's why they're failing. Where is it?"

One question. Specific. The answer should directly unblock you.

## Token economics of loop detection

A retry loop looks like this:
- Attempt 1: 80 tokens
- Attempt 2: 100 tokens (slightly more elaborate)
- Attempt 3: 120 tokens (more elaborate still)
- Attempt 4: 150 tokens (now also explaining why the previous attempts were "close")
- User frustration: priceless

Total: ~450 tokens to not solve the problem.

One 20-token targeted question after attempt 2 costs: 20 tokens to ask, 30 tokens to get the answer, 60 tokens for the correct implementation = 110 tokens to actually solve it.

Detect the loop. Break it early.

## For coding specifically

The most common coding loop patterns:

**The import loop**: Adding different import paths until one accidentally works. Stop — understand the module resolution system instead.

**The type coercion loop**: Casting between types with incrementally more casts. Stop — understand the actual type contract.

**The async/await loop**: Adding await in different places. Stop — draw the async call graph before moving anything.

**The CSS specificity loop**: Adding more and more specific selectors. Stop — inspect the computed styles to see what's actually winning.

**The env variable loop**: Trying different variable names or casing. Stop — print the entire env and check what's actually present.

In every case: understand before retrying. Blind retries are expensive and they teach you nothing.

## The rule, stated plainly

Attempt 1: Try your best approach.
Attempt 2: Allowed if you have a genuinely different diagnosis.
Attempt 3+: Only with an explicit strategy change that you can state in one sentence before the attempt.

If you can't state what's fundamentally different — ask instead of guessing.
