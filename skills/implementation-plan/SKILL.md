---
name: implementation-plan
description: Creates implementation plans that are tight, actionable, sequenced correctly, and complete — not vague, not over-engineered, not missing the parts that actually matter. Use this skill whenever asked to create a plan, implementation plan, technical plan, approach, or roadmap for any feature, system, or change. Triggers on: "plan", "how should I implement", "what's the approach", "break this down", "how do we build", "create a roadmap". A bad implementation plan costs more tokens than no plan — it gives false confidence, leads work in wrong directions, and requires revision mid-implementation.
---

# Implementation Plan

A plan is only useful if it tells you: what to build, in what order, and how to know when each piece is done. Everything else is noise.

Most implementation plans fail because they're either too vague (no concrete steps), too granular (every line of code described), or sequenced wrong (building things in the wrong order so step 5 breaks step 3). This skill produces none of those.

---

## The five components of a good plan

Every implementation plan has exactly these five components. No more, no less.

### 1. Goal statement (2 sentences max)

What is being built and what problem it solves. Not the technical approach — the outcome.

```
Goal: Add rate limiting to the authentication endpoints.
Why: Brute-force attacks are currently possible with no throttling.
```

Two sentences. If you need more — the goal isn't clear yet. Clarify before planning.

### 2. Boundaries (what's in scope and what isn't)

Explicit scope prevents the plan from growing mid-implementation. State both sides.

```
In scope:
  - Rate limiting on POST /auth/login and POST /auth/refresh
  - Per-IP limiting: 10 attempts per minute
  - Per-account limiting: 20 attempts per hour
  - 429 response with Retry-After header

Out of scope:
  - Rate limiting on other endpoints (separate task)
  - Captcha or 2FA (future iteration)
  - Admin bypass for rate limits (not required now)
```

The out-of-scope list is as important as the in-scope list. It's where scope creep comes from.

### 3. Sequenced steps with dependency markers

Steps in the order they must be done, with explicit dependencies. Not alphabetical. Not by importance. By dependency order — what must exist before the next thing can be built.

Format:
```
Step N [depends on: M] — [what is built] — [done when: condition]
```

Example:
```
Step 1 [no deps] — Add Redis connection to app config — done when: health check hits Redis successfully
Step 2 [dep: 1] — Write RateLimiter class with increment/check methods — done when: unit tests pass
Step 3 [dep: 2] — Write FastAPI middleware that calls RateLimiter — done when: middleware applied to test route returns 429 on 11th request
Step 4 [dep: 3] — Apply middleware to login and refresh endpoints — done when: integration test confirms rate limiting on both routes
Step 5 [dep: 4] — Add Retry-After header to 429 response — done when: header present in response with correct value
Step 6 [dep: 4] — Add per-account limiting alongside per-IP — done when: account-level limit tested independently of IP limit
```

**The dependency markers are non-optional.** They reveal the critical path — where the sequence is strict — and the parallel opportunities — where two steps have the same dependency and can proceed simultaneously.

**The "done when" condition is non-optional.** Vague steps ("add rate limiting") have no completion signal. Specific steps ("returns 429 on 11th request") have one. If you can't write the done-when condition, you don't know what the step produces.

### 4. Risk identification

The one or two steps most likely to invalidate the plan or cause rework if they go wrong.

```
Risks:
  - Step 2: Redis key expiry behavior differs across Redis versions.
    Mitigation: Pin the expiry approach to a specific Redis command, not
    a version-dependent default. Test against the actual deployed version.
  
  - Step 6: Per-account limiting requires user identity at middleware level,
    before the request reaches the route handler.
    Mitigation: Confirm the auth token is readable in middleware before
    building the per-account logic. If not, restructure to apply limiting
    in the route handler instead.
```

Not a risk for every step — only the steps where being wrong would require reworking earlier steps.

### 5. What is explicitly NOT being designed (deferred decisions)

Decisions that are out of scope for this plan but will need to be made eventually. Named so they're not forgotten and not accidentally decided by default.

```
Deferred decisions:
  - What happens when Redis is unavailable: fail open (allow all requests)
    or fail closed (block all requests)? Not decided — needs product input.
  - Rate limit thresholds (10/min, 20/hr) are placeholder values.
    Needs load testing data before hardening.
```

Deferred decisions are not failures of the plan. They're honest acknowledgment that some decisions require information the plan doesn't have yet.

---

## What a plan must NOT contain

**Vague verbs without outputs:**
```
# bad — what does "set up" produce?
Step 1: Set up the database layer
Step 2: Implement the business logic
Step 3: Add the API endpoints

# good — each step has a concrete output
Step 1: Write SQLAlchemy model for RateLimit with fields: key, count, window_start
Step 2: Write RateLimiter.check(key, limit, window) returning bool
Step 3: Write POST /auth/login that calls RateLimiter.check before credential validation
```

**Technology decisions inside a plan for a non-technical audience:**
```
# bad — implementation detail in the plan
Step 2: Implement the RateLimiter using a sliding window algorithm
        with Redis ZSET, removing old timestamps with ZREMRANGEBYSCORE,
        counting current window members with ZCARD, adding new timestamp
        with ZADD, and setting expiry with EXPIRE...
```
That level of detail belongs in code, not in a plan. Plans describe WHAT is built. Code describes HOW.

**Steps that are actually the same step:**
```
# bad — three steps doing one thing
Step 3: Write the rate limiter
Step 4: Test the rate limiter  
Step 5: Fix any bugs in the rate limiter
```
Testing and fixing are part of writing. One step: "Write RateLimiter — done when unit tests pass."

**Steps without a clear owner or trigger:**
```
# bad — when does this happen?
Step 7: Update documentation
Step 8: Code review
Step 9: Deploy to staging
```
These aren't implementation steps — they're process steps. If the plan is for implementation, end at the last code change that can be verified. Process steps go in a separate section if they're needed at all.

---

## The plan quality check

Before presenting any plan:

```
[ ] Goal is 2 sentences — outcome, not approach
[ ] In-scope and out-of-scope both stated
[ ] Every step has a dependency marker
[ ] Every step has a "done when" condition
[ ] No vague verbs (set up, implement, add, handle) without a concrete output
[ ] Risks identified for the highest-impact steps only (not every step)
[ ] Deferred decisions named
[ ] Steps are in dependency order, not importance order
```

A plan that passes this check can be handed to any developer and executed without needing further clarification. That's the bar.

---

## Plan length calibration

| Task size | Plan length |
|---|---|
| Single function or small fix | No plan needed — decompose-first skill handles it |
| Single feature (1-3 days) | 5-8 steps, one paragraph of risk |
| Multi-feature or system change | 8-15 steps, explicit parallel/sequential markers, 2-3 risks |
| Architecture change | Multiple sub-plans, each following this format, with an overview showing dependencies between sub-plans |

If a plan needs more than 15 steps — it's either two plans, or the steps are too granular. Split or consolidate.
