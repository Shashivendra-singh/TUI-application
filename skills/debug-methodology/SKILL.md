---
name: debug-methodology
description: Provides a systematic approach to debugging when there is no clear error signal — when the code runs but produces wrong output, when errors are intermittent, or when the stack trace points to a symptom not the cause. Use this skill whenever debugging without a clear error message, whenever the same fix has been tried more than once, or whenever the agent is about to add print statements randomly. Triggers on: "it's not working", "wrong output", "intermittent error", "no error message but...", "I don't know why", or any debugging task where the root cause is not immediately obvious.
---

# Debug Methodology

Random debugging is the most expensive activity in software development. Adding print statements in different places, trying fixes that seem related, restarting the server — these are not debugging. They are noise that occasionally produces a fix by accident and always wastes time.

Systematic debugging finds the root cause in the minimum number of steps. It works because bugs cannot hide from a narrowing process — every step cuts the problem space in half.

---

## The systematic process — five steps

### Step 1: Read the full error before doing anything

The full error. Not the last line. The entire traceback, the full error message, the context.

```
# common mistake — reading only the last line
AttributeError: 'NoneType' object has no attribute 'email'

# what you miss by not reading the full traceback
Traceback (most recent call last):
  File "routes/orders.py", line 47, in create_order
    user = get_user(order_data.user_id)     # ← this returned None
  File "services/user.py", line 23, in get_user
    return db.query(User).filter(          # ← this is why
        User.id == user_id
    ).first()                              # returns None if not found
  File "routes/orders.py", line 48, in create_order
    if user.email:                         # ← this line crashed
AttributeError: 'NoneType' object has no attribute 'email'
```

The full traceback tells you: `get_user()` returned `None` because no user with that ID exists. The fix is not on line 48 — it's handling the missing user at line 47.

**Read the full traceback. Every time. Before touching anything.**

### Step 2: State a specific hypothesis before doing anything

Before changing a single line or adding a single print statement — form a specific hypothesis.

Not: "I think it might be something with the database."

Yes: "I think `get_user()` returns None when the user_id is a string UUID instead of a UUID object, and the ORM filter silently returns no results for a type mismatch."

 a specific hypothesis is falsifiable. You can design an experiment to confirm or reject it. A vague hypothesis produces random changes.

Write the hypothesis in one sentence. If you can't write it — you're not ready to debug yet. Keep reading.

### Step 3: Design the minimum experiment

The smallest change that confirms or refutes your hypothesis.

```python
# hypothesis: get_user() returns None because user_id is a string, not UUID

# minimum experiment — one log line, not a rewrite
def get_user(user_id):
    print(f"DEBUG get_user called with user_id={user_id!r} type={type(user_id)}")
    user = db.query(User).filter(User.id == user_id).first()
    print(f"DEBUG get_user result: {user}")
    return user
```

Run it. Read the output. The hypothesis is either confirmed or refuted.

Do not rewrite the function before confirming the hypothesis. Do not add multiple print statements at once — you won't know which one revealed the problem.

### Step 4: Binary search the problem space

If step 3 doesn't immediately reveal the cause — narrow the problem space by half, not by one.

```
Problem: wrong total displayed on checkout page

Binary search:
  Is the problem in the frontend or backend?
  → Check the API response directly (curl/Postman)
  → Response total is wrong: problem is in backend
  
  Is the problem in the calculation or the database data?
  → Log the raw data before calculation
  → Raw data is correct: problem is in calculation
  
  Is the problem in the discount logic or the tax logic?
  → Test each independently with known inputs
  → Discount is correct, tax is wrong: problem is in tax calculation
  
  Is the problem for all orders or specific conditions?
  → Test with simple order (no discount, single item)
  → Works fine: problem is conditional
  
  Does it fail with specific item types or specific tax rates?
  → Test each: fails with tax_rate=0 (zero-rate items)
  → Root cause: division by zero guard treats tax_rate=0 as "no tax" 
    but the display shows "TAX INCLUDED" incorrectly
```

Each question cuts the problem space in half. Five questions = problem found in 1/32 of the original space.

### Step 5: Fix the root cause, not the symptom

Once the root cause is identified — fix that. Not the place the error appeared.

```
Symptom: AttributeError on line 48
Apparent cause: user is None
Root cause: get_user() has no handling for missing users

Wrong fix (symptoms): add "if user:" guard at line 48
Right fix (root cause): decide what get_user() should do when user doesn't exist
  — Option A: raise NotFoundError (make the absence explicit)
  — Option B: return a NullUser object (if None is meaningful)
  — Option C: the caller should check existence before calling get_user()
```

The wrong fix papers over the symptom. The right fix makes the problem impossible.

---

## The five most useful debugging tools — in order of cost

### 1. Reading the code (free)
Before adding any instrumentation — read the function. Trace it mentally with the failing input. Most bugs are visible if you look at the right place.

### 2. Targeted logging (cheap)
One log statement at the suspected failure point. Not scattered throughout — one precise location.

```python
logger.debug(f"Processing payment: amount={amount!r}, user_id={user_id!r}, type={type(user_id)}")
```

### 3. A reproducing test (valuable)
Write a test that fails with the current code and passes after the fix. This gives you a fast feedback loop and prevents regression.

```python
def test_get_user_with_string_id_raises_not_found():
    # reproduces the bug: string UUID instead of UUID object
    with pytest.raises(NotFoundError):
        get_user("not-a-uuid-object")
```

### 4. REPL / interactive session (fast for logic bugs)
```python
# Python — test the specific function in isolation
python3 -c "
from app.services.user import get_user
from uuid import UUID
result = get_user(UUID('550e8400-e29b-41d4-a716-446655440000'))
print(result)
"
```

### 5. Debugger (for complex state)
Use a debugger when the state is complex and print statements won't capture it. `pdb` in Python, Chrome DevTools in JavaScript, `dlv` in Go.

```python
import pdb; pdb.set_trace()  # breakpoint here
```

---

## Debugging intermittent bugs

Intermittent bugs are timing-dependent, state-dependent, or data-dependent. They don't reproduce consistently because the conditions aren't always met.

**Approach:**
1. Log everything around the failure point (always-on logging, not debug prints)
2. Wait for it to fail
3. Read the logs — the failure will have a pattern (specific user, specific data, specific time)
4. Reproduce with the specific conditions from the logs
5. Fix the root cause — intermittent bugs always have deterministic root causes

The worst response to an intermittent bug: "try it again and see if it happens." That's not debugging — it's hoping. Log first, then wait for evidence.

---

## The debugging anti-patterns that waste the most time

**Random changes**: "Let me try changing this and see if it helps." Every change without a hypothesis is a guess. Guesses occasionally work. They always slow you down.

**Fixing the wrong layer**: The error appears in function A. The cause is in function B. You fix A's symptom instead of B's cause. The bug migrates.

**Adding error handling to hide the problem**: Wrapping the failing line in try/except so it doesn't crash — now it silently produces wrong results instead of an error. Harder to find, not easier.

**Debugging from memory**: "I think this worked last time because..." Go read the code. Your memory of how it works is often wrong.
