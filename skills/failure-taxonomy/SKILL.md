---
name: failure-taxonomy
description: Categorizes failures into actionable types and maps each type to a specific recovery action. Use this skill any time a task fails, produces wrong output, throws an error, or the user says "that's not right", "it's broken", "this didn't work", "still failing", or "same error". Also triggers when the agent is about to retry something that already failed — before any retry, classify the failure. The skill prevents retry loops where the agent varies wording but not strategy.
---

# Failure Taxonomy

When something fails, your first instinct is to fix it. That instinct is wrong. Your first action is to classify it. Unclassified failures produce paraphrased retries — the same wrong approach with different syntax. Classified failures produce targeted recoveries.

## The six failure types

### Type 1: Wrong tool
**Signature**: The approach is fundamentally mismatched to the problem. The code runs but can't solve this class of problem.
**Examples**: Using regex to parse nested JSON. Trying to mock a singleton without a DI container. Using a synchronous client in an async context.
**Recovery**: Stop. Identify the correct tool/approach. Do not iterate on the wrong one.

### Type 2: Wrong assumption
**Signature**: The logic is correct but built on a false premise. The code does what you intended — the intention was wrong.
**Examples**: Assumed the API is REST but it's GraphQL. Assumed the list is sorted but it isn't. Assumed the user ID is an integer but it's a UUID.
**Recovery**: Surface the assumption explicitly. Verify it. Rebuild from the corrected premise.

### Type 3: Right plan, wrong order
**Signature**: All the pieces are correct but sequenced wrong. This often manifests as "works locally, breaks in CI" or "second call fails but first succeeds."
**Examples**: Migrating the schema before seeding reference data. Starting the server before the database is ready. Importing a module before its dependencies are initialized.
**Recovery**: Draw the dependency graph. Re-sequence. Do not add retry logic to paper over ordering issues.

### Type 4: Underspecified input
**Signature**: The task was ambiguous and you guessed wrong. The output is a correct answer to the wrong question.
**Examples**: "Add authentication" — you added JWT, they wanted OAuth. "Fix the performance issue" — you optimized the query, the bottleneck was the N+1 call.
**Recovery**: Ask the one clarifying question that would have prevented this. Ask it now before re-implementing.

### Type 5: Model hallucination
**Signature**: You stated something confidently that is factually wrong — a non-existent API method, a wrong parameter name, a library version that doesn't have that feature.
**Examples**: `requests.get(timeout=connect=5)` — that's not valid syntax. `useState(initializer, deps)` — that's useEffect's signature. Telling the user a function exists when it doesn't.
**Recovery**: Acknowledge the hallucination explicitly. Look it up or say you can't verify. Do not just try again with similar confidence.

### Type 6: Environment / context mismatch
**Signature**: The code is correct for a different environment than the one it's running in. Works in your mental model, fails in their actual setup.
**Examples**: Path separator differences (Windows vs Unix). Node version doesn't support that ES feature. The env variable exists locally but not in the container.
**Recovery**: Ask about their environment. Do not fix code that is correct — fix the environment mismatch.

## The classification protocol

When something fails:

```
1. Read the error / wrong output carefully (the first time, not a skim)
2. Classify: Type 1/2/3/4/5/6?
3. State the classification before proposing a fix:
   "This is a Type 2 (wrong assumption) — I assumed X but the error shows Y"
4. Apply the mapped recovery action for that type
5. If classification is unclear: state the two most likely types and what information would distinguish them
```

## The retry gate

Before any retry after a failure, you must answer:
- What type was the failure?
- What am I changing in this retry that addresses the root cause of that type?

If you can't answer the second question — you're not ready to retry. Ask instead.

## ACE integration

Log every classified failure to the playbook:
```
failure-type: [1-6]
context: [what task class triggered this]
pattern: [what signal identified the type]
anti-pattern: [what retry was tempting but wrong]
```

Failures of the same type in the same context are the richest learning signal. If you keep hitting Type 2 (wrong assumption) on API integration tasks, that's a skill to build — not a coincidence.
