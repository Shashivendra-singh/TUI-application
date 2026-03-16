---
name: comment-discipline
description: Enforces a strict comment philosophy — every comment must earn its place by saying something the code cannot say itself. Use this skill on EVERY code response without exception. Triggers always when writing code. The most common form of noise in AI-generated code is unnecessary comments — comments that describe what the next line does, restate the function name, narrate the happy path, or label obvious operations. These comments make code harder to read, not easier, because the reader has to process both the comment and the code.
---

# Comment Discipline

A comment that describes what the code does is redundant. The code already says what it does. A comment that explains WHY the code does it — that's valuable. That's what comments are for.

The test for every comment before writing it:

> **"Does the code say this already?"**
> If yes — delete the comment. The code is enough.
> If no — the comment earns its place.

---

## The only four reasons a comment is justified

### Reason 1: The WHY is not in the code

The code shows HOW. The comment explains WHY this approach was chosen over the obvious alternative.

```python
# good — explains a non-obvious decision
# Using a 5-minute window rather than exact match because the payment
# gateway timestamps can drift up to 90 seconds from server time
if abs(event.timestamp - payment.created_at) < timedelta(minutes=5):
    reconcile(event, payment)
```

Without the comment: the reader sees the 5-minute window and wonders why it's not exact. They might "fix" it. The comment prevents that.

```python
# bad — the code already says this
# Check if the difference is less than 5 minutes
if abs(event.timestamp - payment.created_at) < timedelta(minutes=5):
```

### Reason 2: A non-obvious side effect or constraint

Something about the code's behavior that isn't visible from reading it — an external dependency, a performance cliff, a known limitation, an ordering requirement.

```python
# good — constraint that isn't visible in the code
# Must be called AFTER commit() — the notification service reads
# from the replica which has a ~200ms replication lag
await notify_user(user_id)
```

```python
# good — non-obvious performance behavior
# This loads the entire result set into memory.
# For tables > 100k rows use streaming_query() instead.
results = db.query(Report).filter(...).all()
```

### Reason 3: Explaining a workaround or known limitation

When you're doing something that looks wrong but is intentional — the comment prevents future "fixes" that reintroduce the bug.

```python
# good — prevents well-meaning regressions
# Intentionally not using the cached value here.
# The cache is stale for up to 30 seconds after a plan change,
# which causes incorrect billing calculations. See issue #1847.
subscription = db.query(Subscription).filter(...).first()
```

### Reason 4: Documenting a public interface (docstrings only)

Public functions, classes, and modules that will be used by other developers get docstrings. Not line-by-line comments — a single docstring at the top that states:
- What it does (one sentence)
- What it raises (if anything)
- What is NOT its responsibility

```python
def charge_subscription(user_id: UUID, amount: Decimal) -> ChargeResult:
    """
    Charges the user's payment method for a subscription renewal.

    Raises StripeError if the charge fails.
    Does NOT send confirmation email — caller is responsible.
    """
```

---

## The comments that must be deleted

### Narrating the happy path
```python
# bad
# Get the user from the database
user = get_user(user_id)

# Check if the user is active
if not user.is_active:
    raise InactiveUserError()

# Process the payment
result = process_payment(user, amount)

# Return the result
return result
```

Every one of these comments restates the line below it. Delete all four. The code is perfectly readable without them.

### Section headers for short functions
```python
# bad
def validate_and_save(data):
    # Validation
    if not data.get("email"):
        raise ValidationError("Email required")
    
    # Save
    record = Record(**data)
    db.add(record)
    db.commit()
    
    # Return
    return record
```

Section headers in a 10-line function add noise without adding navigation. If the function needs section headers to be readable — it needs to be split into separate functions, not commented.

### Restating the function name
```python
# bad
# This function calculates the total price
def calculate_total_price(items):
    ...

# bad
# UserService handles user-related operations
class UserService:
    ...
```

The name already says this. The comment is a duplicate.

### Obvious operations
```python
# bad
i += 1  # increment i
users = []  # initialize empty list
return result  # return the result
```

### TODO comments that will never be addressed
```python
# bad
# TODO: add error handling
# TODO: validate input
# TODO: handle edge cases
# FIXME: this is slow
```

If it needs to be done — do it now. If it won't be done — delete it. TODOs that live forever become accepted problems. If it's tracked elsewhere (issue tracker, debt register) — say where:

```python
# tracked: github.com/org/repo/issues/234
```

One line. A pointer. Not a placeholder that implies the work is happening.

---

## The comment-to-code ratio

A well-written function has:
- 0 inline comments for code under 20 lines that follows clear patterns
- 1-3 inline comments maximum for complex logic (edge cases, non-obvious constraints)
- 1 docstring for public API functions
- 0 section headers unless the function is genuinely long (50+ lines, unavoidably)

If you find yourself writing more comments than this — the code needs to be clearer, not better explained.

---

## The refactor test

When you feel the urge to add an explanatory comment, first ask: can the code say this itself?

```python
# tempted to write: "get active premium users"
users = db.query(User).filter(
    User.is_active == True,
    User.tier == "premium"
).all()

# better — let the code say it
active_premium_users = get_active_premium_users()
# or
active_premium_users = db.query(User).filter(
    User.is_active == True,
    User.tier == "premium"
).all()
```

A well-named variable or function often makes the comment unnecessary. Try that first.
