---
name: codebase-orientation
description: Maps the structure, conventions, and load-bearing patterns of an unfamiliar codebase before writing a single line of code. Use this skill at the start of any session involving a codebase the agent hasn't worked in before, or after a gap where the codebase may have changed. Triggers on: first task in a new project, "I have a codebase", "here's my project", working in a repo for the first time, or any task where the agent doesn't know the project structure. Working blind in an unfamiliar codebase produces wrong conventions, duplicate code, broken patterns, and fixes that miss the actual architecture.
---

# Codebase Orientation

Walking into an unfamiliar codebase and immediately writing code is like performing surgery without reading the patient's chart. You might do the technically correct thing in completely the wrong place.

Orientation comes first. It takes 5 minutes. It prevents hours of rework from violating conventions you didn't know existed.

---

## The orientation map — 6 things to find first

Run through these in order. Each one narrows how you work in the codebase.

### 1. Project structure (2 minutes)
```bash
find . -type f -name "*.py" | head -50   # or .ts, .go, .rs etc.
ls -la
cat README.md 2>/dev/null | head -40
```

Find:
- Where do features live? (`/features`, `/modules`, `/src`, `/app`?)
- Where do tests live? (same directory, `/tests`, `/spec`?)
- Is there a shared utilities layer? (`/common`, `/utils`, `/shared`?)
- Is there an entry point? (`main.py`, `index.ts`, `cmd/`?)

One paragraph summary of what you found. This is your map.

### 2. Conventions in use (2 minutes)
Read 2-3 existing files in the area you'll be working. Find:
- Naming conventions (snake_case, camelCase, PascalCase — often mixed by layer)
- Import style (relative or absolute? barrel files?)
- Error handling pattern (exceptions? result types? error codes?)
- Async pattern (async/await? callbacks? promises? coroutines?)
- Comment style (docstrings? inline? none?)

These are the conventions your code must follow. Not the conventions you prefer. The ones already here.

### 3. The dependency layer (1 minute)
Read `requirements.txt`, `package.json`, `go.mod`, or equivalent.

Find:
- What web framework? (FastAPI, Express, Gin, etc.)
- What ORM/DB layer? (SQLAlchemy, Prisma, GORM, etc.)
- What testing framework? (pytest, jest, go test, etc.)
- Any notable domain-specific libraries?

This tells you what tools are available and which ones to use. Don't introduce new dependencies if the existing ones cover the need.

### 4. The data model (1 minute)
Find where the core data structures are defined:
- ORM models, Pydantic schemas, TypeScript interfaces, Go structs
- Database schema or migrations directory

Read the models relevant to your task. This tells you the actual field names, types, and relationships — not what you'd guess them to be.

### 5. An existing feature as a reference implementation (2 minutes)
Find a feature similar to what you're about to build. Read it end to end:
- How does a request enter the system?
- How does it get validated?
- How does it reach the data layer?
- What does a typical response look like?

This is your template. Your new feature should look architecturally identical to this one — same layers, same patterns, same error handling. Don't invent a new pattern when one already exists.

### 6. The test style (1 minute)
Read 2-3 existing tests in the area you'll be working.

Find:
- Are tests unit or integration?
- What does the test data setup look like? (fixtures? factories? inline dicts?)
- Are there test utilities you should use instead of writing your own?
- What does a passing test look like for this type of code?

Your tests should look like these. Not like tests from a different codebase.

---

## The orientation summary

After orientation, write a 5-line summary before starting any implementation:

```
Codebase orientation:
  Structure: FastAPI app, layered as router → service → repository
  Conventions: async throughout, snake_case, pydantic for all I/O
  Error handling: service raises domain exceptions, router catches → HTTP codes
  Reference feature: user CRUD in /features/users/ — will follow same pattern
  Data model: User has id (UUID), email, created_at, tier (enum)
```

This summary is also your checklist. Before presenting code, verify your implementation matches it.

---

## Orientation anti-patterns

**Diving in without reading conventions**
You write synchronous code in an async codebase. Every function you write needs to be rewritten.

**Using the wrong layer for business logic**
You put validation in the router because that's where you started reading. The codebase puts it in the service. Your PR gets rejected and rewritten.

**Inventing a utility that already exists**
You write a `format_currency()` function. There are already three in `utils/formatting.py`. Now there are four and nobody knows which one is canonical.

**Using a different error handling pattern**
You return `{"error": "not found"}` from a route. Everything else raises `NotFoundError` which gets caught by global middleware. Your endpoint is the only one that doesn't return a proper HTTP 404.

**Writing tests in a different style**
You write unit tests with inline data. The codebase uses factories and an integration test database. Your tests pass locally and fail in CI.

All of these cost tokens to fix. All are preventable by reading first.

---

## Partial orientation for focused tasks

If you only need to touch one module:

```
Focused orientation: [module name]
  Read: the 2-3 files I'll be touching
  Pattern: [what pattern these files follow]
  Reuse: [any utilities in this module I should use]
  Tests: [how existing tests in this module are structured]
```

3 minutes. Still prevents the most common violations.

---

## The orientation payoff

Time spent orienting: 5-10 minutes of tokens.
Time saved from not violating conventions: 1-3 rounds of "that's not how we do it here" corrections, each costing a full re-implementation.

Orient first. Always.
