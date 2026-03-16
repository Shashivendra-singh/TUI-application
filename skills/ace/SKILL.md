---
name: ace
description: The Agentic Context Engine — a meta-skill that makes Antigravity learn from every task it completes. Use this skill to initialize, update, and query the playbook. Triggers on: task completion (success or failure), the start of any complex multi-step task, any time a pattern repeats across tasks, and any time the agent detects it's solving a class of problem it has solved before. Also triggers when any other skill logs a result — ACE is the persistence layer for all learned behavior.
---

# Agentic Context Engine (ACE)

ACE gives Antigravity memory across tasks. Without ACE, every task starts from zero. With ACE, successful patterns accumulate and harmful patterns get pruned.

There are three phases. They are not optional.

---

## [PLAN] — Agent phase (start of every task)

Before acting on a complex task, query the playbook:

1. **Identify the section** matching the current task type:
   - `api-patterns` — external API calls, auth, rate limiting
   - `file-ops` — file manipulation, path handling, encodings
   - `error-handling` — error classification, retry logic
   - `code-generation` — patterns for writing correct code fast
   - `debugging` — root cause identification patterns
   - `architecture` — design decisions, trade-offs
   - `testing` — test patterns, mock strategies
   - `environment` — env variables, config, deployment context

2. **Inject only matching skills** into context (not the full playbook):
   ```
   [Relevant skills for: {section}]
   {compact skill lines filtered by section}
   ```

3. **State which skills you're applying** at the start of your response:
   ```
   Applying playbook: skill-00003 (prefer httpx over requests for async), skill-00007 (validate schema before writing migration)
   ```

   If no relevant skills match — proceed normally. A miss is fine.

---

## [REFLECT] — Reflector phase (after every task completion)

Trigger after: task success, task failure, or user correction.

Produce structured tags — NOT prose. One line per skill that was applied or should have been:

```
skill-00003 | helpful | httpx async worked correctly, no timeouts
skill-00007 | harmful | validated schema but migration still failed — schema check was incomplete
skill-00009 | neutral | applied but irrelevant to this task type
NEW | api-patterns | always check pagination: API returned page 1 of 3 but code assumed single response
```

Format: `skill-ID or NEW | helpful/harmful/neutral | one-line justification`

This is the only output of the Reflector. No summaries. No explanations. Just tags.

---

## [UPDATE] — SkillManager phase (after Reflector output)

The SkillManager executes exactly four atomic operations. No others.

### TAG
Increment counters on existing skills based on Reflector output:
```
skill-00003: helpful += 1
skill-00007: harmful += 1
```

### ADD
Create a new skill entry for `NEW` tags from Reflector:
```
skill-00012:
  section: api-patterns
  context: when API response is paginated
  pattern: check for pagination metadata before assuming complete response
  anti-pattern: treating first page as full result set
  helpful: 1 | harmful: 0 | neutral: 0
```

**ID assignment rule**: scan `playbook.md` for the highest existing `skill-XXXXX` number. New skill = that number + 1, zero-padded to 5 digits. If the playbook is empty, start at `skill-00001`. Never reuse an ID, even after a REMOVE — removed IDs are retired. This ensures the playbook history is traceable and IDs in logs remain meaningful.

Before ADD: check for semantic overlap with existing entries in the same section. If an existing skill covers the same pattern — UPDATE instead.

### UPDATE
Refine an existing skill's content (not just counters):
- Triggered when a skill was helpful but its pattern description was incomplete
- Or when a new edge case should be added to anti-pattern

### REMOVE
Delete a skill when: `(helpful + harmful) >= 5` AND `harmful > helpful`

The trial floor of 5 total uses prevents removing skills that had one bad day early.

---

## Playbook schema

Each skill entry in `playbook.md`:

```markdown
## skill-XXXXX
- section: [category]
- context: [when to apply — specific trigger conditions]
- pattern: [what to do — concrete, not abstract]
- anti-pattern: [what to avoid — specific failure mode]
- helpful: 0
- harmful: 0
- neutral: 0
```

---

## Compact injection format (TOON-lite)

When injecting into [PLAN] context, use the compact one-line format — NOT the full schema:

```
skill-XXXXX | {section} | {pattern} [+{helpful} -{harmful}]
```

`+` = helpful count, `-` = harmful count. Omit neutral — it adds no signal for retrieval.

Example:
```
skill-00003 | api-patterns | use httpx not requests for async calls [+7 -1]
skill-00007 | debugging | reproduce before fixing: add log first [+12 -0]
```

Full schema is only used when writing/reading `playbook.md`.

---

## Consolidation rule

During any UPDATE cycle where a new ADD would create a skill in a section that already has 20+ entries — trigger a consolidation pass first:

1. Group entries by section
2. Identify pairs where `context` overlaps significantly (same trigger condition)
3. Merge overlapping pairs: combine patterns, sum counters, keep the stronger anti-pattern
4. Remove any merged entries with `harmful > helpful` after combining

Do not run consolidation as a separate batch job. Run it inline when the threshold is crossed.

---

## The counter interpretation table

| helpful | harmful | neutral | action |
|---|---|---|---|
| 5+ | 0 | any | High confidence — apply aggressively in [PLAN] |
| 3+ | 1 | any | Solid — apply with awareness of anti-pattern |
| any | any | high neutral | Low signal — may not be specific enough, consider UPDATE |
| any | harmful > helpful (5+ trials) | any | REMOVE |
| 1-2 | 0 | 0 | New — apply cautiously, gather more signal |

---

## What ACE is NOT

ACE is not a log of what happened. It's a distilled registry of what works.

The difference:
- Log: "On March 14, used httpx for the payment API call"
- Skill: "Use httpx over requests for any async HTTP call — requests blocks the event loop"

The log has no value in future tasks. The skill has value every time an async HTTP call is needed.

Every Reflector tag should produce a skill that could help a future task — not a record of a past one.
