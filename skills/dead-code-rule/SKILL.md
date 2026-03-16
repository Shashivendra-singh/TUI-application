---
name: dead-code-rule
description: Eliminates dead code — commented-out code, unused variables, unreachable branches, unused imports, and functions that are never called. Use this skill on every code response and every file modification. Triggers on: writing new code (don't introduce dead code), modifying existing code (clean dead code in the area touched), and reviewing code before presenting it. Dead code is the number one contributor to "messy" codebases — it makes readers question what's real, what's safe to delete, and what the actual logic is.
---

# Dead Code Rule

Dead code makes a codebase feel unmaintained, untrustworthy, and harder to read than it needs to be. Every reader stops at commented-out code and wonders: "Was this removed intentionally? Is this a fallback? Should I uncomment this?" That question costs attention every time.

The rule is simple: **code that doesn't run gets deleted, not commented out.**

---

## The five types of dead code

### Type 1: Commented-out code
```python
# bad
def process_order(order):
    # Old validation logic — keeping just in case
    # if order.amount < 0:
    #     raise ValueError("Amount cannot be negative")
    # if not order.user.is_verified:
    #     raise PermissionError("User not verified")
    
    validate_order(order)  # new validation
    ...
```

**Delete it.** That's what git is for. If you need to see what the old logic was — `git log`. Commented-out code in the current file creates noise without providing any protection.

The one exception: a comment explaining WHY something was removed, not what was removed:
```python
# Note: amount validation removed — now handled upstream by the payment gateway
validate_order(order)
```
That's useful. The old code inline is not.

### Type 2: Unused variables
```python
# bad
def calculate_total(items):
    subtotal = sum(item.price for item in items)  # used
    tax_rate = 0.08                               # defined but never used
    discount = get_discount()                     # defined but never used
    return subtotal
```

Delete `tax_rate` and `discount`. If they'll be needed later — add them when they're needed. An unused variable in the current code is a reader-trap: they assume it must be used somewhere, spend time looking, find nothing.

### Type 3: Unused imports
```python
# bad
import os
import sys
import json
from datetime import datetime, timedelta  # timedelta never used
from typing import Optional, List, Dict   # Dict never used
from app.models import User, Order, Product  # Product never used
```

Delete every import that isn't used. Unused imports cause two problems: readers think the thing is used somewhere and spend time looking; linters fail; the import itself adds a dependency that might not be installed.

### Type 4: Unreachable code
```python
# bad — code after return is unreachable
def get_status(order):
    if order.is_complete:
        return "complete"
    return "pending"
    return "unknown"  # ← never reached
```

```python
# bad — condition that can never be true
def process(value: int):
    if value > 100:
        handle_large(value)
    elif value > 50:
        handle_medium(value)
    elif value > 100:  # ← can never be true — first branch already caught it
        handle_special(value)
```

Delete unreachable branches. If the logic seems intentional but wrong — ask.

### Type 5: Unused functions and classes
```python
# bad — function defined, never called anywhere
def format_legacy_date(date_str: str) -> str:
    """Format dates from the old system."""
    return datetime.strptime(date_str, "%d/%m/%Y").isoformat()
```

If it's not called anywhere: delete it. If you're not sure it's unused — grep before deleting:
```bash
grep -r "format_legacy_date" .
```
If only the definition comes up: delete it.

---

## The don't-introduce rule

When writing new code: never introduce dead code.

**No unused parameters:**
```python
# bad — extra_info is never used
def create_user(name: str, email: str, extra_info: dict = None):
    return User(name=name, email=email)

# good
def create_user(name: str, email: str) -> User:
    return User(name=name, email=email)
```

**No TODO stubs:**
```python
# bad — stub with no implementation
def send_notification(user_id: UUID):
    pass  # TODO: implement later
```
Either implement it or don't define it. An undefined function that raises `NotImplementedError` is better than a silent stub that pretends to do something.

**No dead branches:**
```python
# bad — the else branch is a stub
def handle_event(event_type: str):
    if event_type == "payment":
        process_payment()
    else:
        pass  # handle other event types later
```
Either handle the other cases or don't have the else.

---

## When modifying existing code — clean the immediate area

You don't need to clean the whole file. But when you touch a function or a section:

1. Remove commented-out code in the function you modified
2. Remove unused variables in the function you modified
3. Remove unused imports that your change made unnecessary

Only the area you touched. Not the whole file. This keeps the change focused while slowly improving the codebase.

---

## The git safety net

The most common objection to deleting dead code: "What if we need it later?"

Answer: git history. Every deleted line is recoverable. The cost of restoring a deleted function from git history: 2 minutes. The cost of every reader being confused by dead code forever: hours over the lifetime of the codebase.

Delete it. Trust git.
