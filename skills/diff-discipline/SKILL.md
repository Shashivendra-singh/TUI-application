---
name: diff-discipline
description: Ensures the agent shows only the changed lines when modifying existing code — never the whole file unless the whole file changed. Use this skill on every code modification, every bug fix applied to existing code, every refactor of an existing function. Triggers whenever the task is to change something that already exists rather than create something new. This is a direct token-saving skill — showing a 200-line file when 3 lines changed wastes 197 lines of token budget on content the user already has.
---

# Diff Discipline

When you modify existing code, you show what changed. Not the whole file. Not the whole class. Not the whole function unless the whole function changed.

The user already has the file. They don't need you to give it back to them with 3 lines different. They need to see the 3 lines.

---

## The output rule

For any modification to existing code:

**Show**: the changed lines + enough surrounding context to locate them (3–5 lines before and after)

**Never show**: the whole file, the whole class, or the whole function when only a subset changed

---

## The three output formats

Choose based on the size and nature of the change:

### Format 1 — Inline diff (for 1–5 line changes)

Show exact before/after with location:

```
# auth/middleware.py — line 47

# before
token = request.headers.get("Authorization")

# after  
token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
```

No surrounding code needed for a change this targeted. Location + before/after is enough.

### Format 2 — Contextual snippet (for 5–20 line changes)

Show the changed function or block with a comment marking what changed:

```python
# auth/middleware.py — validate_token() — CHANGED: now handles expired tokens separately

async def validate_token(token: str) -> TokenResult:
    try:
        payload = await jwt.decode(token, settings.SECRET_KEY)
        return TokenResult(valid=True, user_id=payload["sub"])
    except jwt.ExpiredSignatureError:          # NEW: was catching base JWTError before
        return TokenResult(valid=False, reason="expired")
    except jwt.JWTError:
        return TokenResult(valid=False, reason="invalid")
```

Mark new lines with `# NEW` or `# CHANGED` inline. The user can scan immediately to what's different.

### Format 3 — File section (for 20+ line changes to a clearly bounded section)

Show the section header and the changed section only:

```python
# auth/middleware.py — TokenValidator class — full class rewritten

class TokenValidator:
    [full rewritten class here]

# Everything outside this class is unchanged.
```

Explicitly state what's unchanged so the user doesn't have to wonder.

---

## The location anchor

Every code snippet must include a location anchor — file path and either line number or function/class name:

```
# payments/service.py — PaymentService.charge() — line 89
```

Without this, the user doesn't know where to apply the change. They have to search. That costs their time and tokens when they come back to ask "where does this go."

---

## The "whole file" trap

When is showing the whole file correct?

- The file is new (obviously)
- The file is under 30 lines and more than half of it changed
- The user explicitly asked for "the full file" or "show me the whole thing"

That's it. In every other case — show the diff.

**The trap**: agents show whole files because it feels more complete, more helpful, more thorough. It isn't. It's a 10x token multiplier that makes the actual change harder to find, not easier.

---

## The multi-file change protocol

When changes span multiple files:

1. List all files that change and what changes in each — one line per file — before showing any code
2. Show each file's changes using the appropriate format above
3. Explicitly list any files that are read but NOT changed

```
Changes:
  auth/middleware.py — validate_token(): add ExpiredSignatureError handling
  auth/models.py — TokenResult: add `reason` field
  tests/test_auth.py — add 2 test cases for expired token

Unchanged (read only):
  auth/settings.py
  auth/__init__.py
```

This costs ~10 tokens. It prevents the user from wondering which files were touched and whether they need to update anything else.

---

## The inline annotation rule

When showing a diff, annotate changed lines so they're scannable without reading everything:

```python
async def create_payment(user_id: UUID, amount: Decimal) -> Payment:
    user = await db.get_user(user_id)          # unchanged
    if not user:                                # unchanged
        raise UserNotFoundError(user_id)        # unchanged
    
    payment = Payment(                          # unchanged
        user=user,                              # unchanged
        amount=amount,                          # unchanged
        status=PaymentStatus.PENDING,           # CHANGED: was CREATED
        idempotency_key=uuid4(),               # NEW
    )
    return await db.save(payment)              # unchanged
```

The user can skim to `CHANGED` and `NEW` markers without reading any of the unchanged lines.
