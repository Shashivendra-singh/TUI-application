---
name: git-discipline
description: Enforces clean git hygiene — atomic commits, meaningful messages, never committing broken state, and keeping commits reviewable. Use this skill on every task that involves git operations: committing, writing commit messages, suggesting what to stage, or structuring a series of changes. Triggers on: any mention of git, commit, push, PR, branch, staging, or any task that produces code changes that will be version-controlled. Agents produce terrible commit messages and commit everything in one blob — this skill fixes both.
---

# Git Discipline

Git history is documentation. A well-maintained git history tells the story of how a codebase evolved — what changed, why, and in what order. A bad git history is a pile of "fix", "update", and "WIP" commits that tells you nothing.

When something breaks in production at 2am, the git history is how you find what changed. Make it useful.

---

## Rule 1: One logical change per commit

A commit should contain exactly one logical change — one feature, one fix, one refactor. Not "everything I did today."

**Signs a commit needs to be split:**
- The commit message requires "and" to describe what it did
- The diff touches unrelated files for unrelated reasons
- Reverting the commit would undo more than one thing

```bash
# bad — one commit with three unrelated changes
git add .
git commit -m "Add user endpoint, fix payment bug, update dependencies"

# good — three commits, each reversible independently
git add src/routes/users.py tests/test_users.py
git commit -m "feat(users): add GET /users/{id} endpoint"

git add src/services/payment.py
git commit -m "fix(payment): prevent double-charge on network retry"

git add requirements.txt
git commit -m "chore(deps): upgrade httpx to 0.27.0"
```

---

## Rule 2: Commit messages that explain the why

The diff already shows what changed. The commit message explains why it changed.

**The format that works:**

```
type(scope): short summary under 72 characters

Optional body: why this change was made, what problem it solves,
what alternatives were considered and rejected.

Fixes #123
```

**Types:**
- `feat` — new feature
- `fix` — bug fix
- `refactor` — code change that neither fixes a bug nor adds a feature
- `test` — adding or correcting tests
- `docs` — documentation only
- `chore` — maintenance (deps, config, build)
- `perf` — performance improvement

```
# bad commit messages
"fix"
"update payment"
"WIP"
"changes"
"addressing feedback"
"asdf"
"final version"
"final version 2"

# good commit messages
"fix(auth): prevent session fixation on login"
"feat(orders): add bulk cancel endpoint for admin users"
"refactor(db): replace raw SQL with ORM in user queries"
"perf(search): add index on users.email — query was full table scan"
```

**The body earns its place when:**
- The change is non-obvious without context
- A bug was subtle and the fix needs explanation
- An alternative approach was rejected for a specific reason

```
fix(payment): skip idempotency check for zero-amount charges

The Stripe idempotency key check was failing for $0 charges
because we generate the key from amount+user_id, and multiple
$0 charges for the same user produce identical keys.

Zero-amount charges are legitimate (free trial activations) and
don't risk double-charging, so the idempotency check is skipped
for amount == 0.

Fixes #892
```

---

## Rule 3: Never commit broken state to main

The main/master branch must always be in a deployable state. Every commit on main should pass all tests.

**Before committing to main:**
- Tests pass locally
- Linting passes
- The application starts

**For work in progress:** use a feature branch. Commit broken state freely on feature branches — that's what they're for. Squash or clean up before merging.

```bash
# wrong — committing broken code to main "to save progress"
git checkout main
git add .
git commit -m "WIP - broken but saving"

# right — use a branch
git checkout -b feat/user-notifications
git add .
git commit -m "WIP: notification service skeleton"
# keep working... tests pass...
git checkout main
git merge feat/user-notifications
```

---

## Rule 4: Stage precisely — not `git add .`

`git add .` stages everything including files you didn't intend to commit: debug prints, temporary test files, editor config changes, `.env` files.

```bash
# bad — stages everything blindly
git add .

# good — stage specific files
git add src/services/user.py tests/test_user.py

# or — interactive staging to pick specific hunks within a file
git add -p src/services/user.py
```

**Before every commit, review what you're staging:**
```bash
git diff --staged  # see exactly what will be committed
```

One minute of reviewing prevents accidentally committing a hardcoded API key or a debug `print("HERE")` statement.

---

## Rule 5: .gitignore before first commit

Before the first commit in any project, verify these are in `.gitignore`:

```gitignore
# Secrets and environment
.env
.env.local
.env.*.local
*.pem
*.key

# Dependencies (committed in lock files, not the actual packages)
node_modules/
__pycache__/
*.pyc
.venv/
venv/

# Build artifacts
dist/
build/
*.egg-info/

# Editor and OS
.DS_Store
.idea/
.vscode/
*.swp

# Test artifacts
.coverage
htmlcov/
.pytest_cache/
```

A `.env` file committed once is a credential leak that lives in git history forever — even after deletion. `git filter-branch` to remove it is painful. The `.gitignore` takes 30 seconds.

---

## The commit message test

Read your commit message without looking at the diff. Does it tell someone six months from now:
- What area of the system changed?
- What the change accomplished?
- Why it was necessary (if non-obvious)?

If no — rewrite it. The message outlives the context you have right now. Write it for the person who has none of that context.

---

## Quick reference: what goes in one commit

| Situation | Commit strategy |
|---|---|
| Single bug fix | One commit |
| New feature with tests | One commit (feature + tests together) |
| Refactor then feature | Two commits: refactor first, then feature |
| Bug fix discovered while building feature | Two commits: fix first (so it's independently revertable), then feature |
| Dependency upgrade | Separate commit from code changes |
| Multiple unrelated fixes | One commit each |
