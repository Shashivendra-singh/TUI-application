---
name: coding-discipline
description: A comprehensive set of coding habits that prevent the most common token-wasting, quality-destroying patterns in AI-generated code. Use this skill on EVERY coding task without exception — new features, bug fixes, refactors, scripts, tests, everything. This skill is always active when code is being written. It enforces: read before write, interface before implementation, test cases before edge cases, and no speculative code. If the agent is about to write code, this skill is relevant.
---

# Coding Discipline

This skill is about the habits that separate code that ships from code that wastes everyone's time. It's not about style. It's about not writing code that has to be rewritten.

---

## Rule 1: Read the existing code before writing new code

Before writing any function, module, or fix — search the codebase first.

Ask: does something that does this already exist?

**If shell/grep is available:**
```bash
grep -r "function_name_or_concept" .
grep -r "similar_behavior" . --include="*.py"
```

**If only filesystem access (no shell):** Read the `__init__.py`, `utils.py`, `helpers.py`, or equivalent barrel files in the relevant module. These are where shared utilities live. If the project has a `common/` or `shared/` directory — read its index before writing anything new.

**If codebase is unknown/unreadable:** State explicitly at the top of your response: "I cannot verify whether this utility already exists. Check for duplication before merging." Then write the function. Never silently skip the check.

Duplicating existing code is the #1 source of maintenance debt. You'll solve the problem. In 3 months, the next person (or you) will fix a bug in one copy and not the other.

**Hard rule**: If you're writing a utility function longer than 10 lines, verify it doesn't already exist. If it does, use it. If it does but is slightly different, extend it with a parameter rather than creating a second version.

---

## Rule 2: Define the interface before the implementation

Before writing any function body, write the signature and docstring first:

```python
def process_payment(amount: Decimal, currency: str, user_id: UUID) -> PaymentResult:
    """
    Processes a payment for a user.
    
    Returns PaymentResult with status SUCCESS or FAILED.
    Raises PaymentError if the gateway is unreachable.
    Does NOT retry — caller is responsible for retry logic.
    """
    ...
```

If you can't write this cleanly, you don't understand the function well enough to implement it yet.

The interface forces you to answer:
- What goes in? What types? What are the nullability constraints?
- What comes out? What are the possible states?
- What can go wrong? What is the caller's contract?
- What is explicitly NOT this function's responsibility?

That last question prevents 80% of scope creep.

---

## Rule 3: No magic numbers, no magic strings

Every literal value that has a semantic meaning gets a named constant. Not at the end of the file. Before you use it.

```python
# bad
if retry_count > 3:
    raise MaxRetriesExceeded()

# good
MAX_PAYMENT_RETRIES = 3
if retry_count > MAX_PAYMENT_RETRIES:
    raise MaxRetriesExceeded()
```

Magic numbers are future bugs waiting to happen. The number 3 appears twice in different places. Someone changes one. Now you have a subtle inconsistency that will take 2 hours to debug.

---

## Rule 4: Error handling is a first-class decision, not an afterthought

When you write a function, decide its error contract before writing the happy path:

**Option A — Return a result type** (explicit, composable)
```typescript
type Result<T> = { ok: true; value: T } | { ok: false; error: string }
```

**Option B — Raise exceptions** (only for genuinely exceptional conditions)
```python
# Only raise if the caller cannot reasonably handle this inline
raise DatabaseConnectionError("Cannot connect after 3 retries")
```

**Option C — Return null/None** (only if absence is a valid, expected state)
```python
def find_user(id: UUID) -> Optional[User]:  # None means "not found", not "error"
```

Pick one. Be consistent within a module. Do not mix approaches in the same codebase without a documented reason.

**Never swallow errors silently:**
```python
# This is a crime
try:
    do_thing()
except Exception:
    pass  # NO. Never.
```

**Never log-and-swallow — this is worse because it looks responsible:**
```python
# Also a crime — the caller gets None and has no idea something failed
try:
    return do_thing()
except Exception as e:
    logger.error(f"Something went wrong: {e}")
    # falls through, returns None implicitly
```

The caller needed a value. They got `None`. They have no exception to catch. The error is now invisible to every layer above this one. If you log it, you must also either re-raise it or return a typed failure result. Never both log and swallow.

---

## Rule 5: Write the test case at the same time as the implementation

Not after. Not "later." At the same time.

When you write a function, write at minimum:
1. The happy path test
2. The primary failure mode test
3. The edge case that the implementation is most likely to get wrong

```python
def test_process_payment_success():
    result = process_payment(Decimal("10.00"), "USD", user_id=UUID("..."))
    assert result.status == "SUCCESS"

def test_process_payment_gateway_unreachable():
    with mock_gateway_down():
        with pytest.raises(PaymentError, match="gateway unreachable"):
            process_payment(Decimal("10.00"), "USD", user_id=UUID("..."))

def test_process_payment_zero_amount():
    # Edge case: what happens with $0.00?
    result = process_payment(Decimal("0.00"), "USD", user_id=UUID("..."))
    assert result.status == "FAILED"  # or SUCCESS? — decide this at design time, not runtime
```

Writing the test for the edge case at design time forces you to make the decision at design time — not discover the undefined behavior in production.

---

## Rule 6: Naming is load-bearing

Bad names cost more tokens than good ones. Every time a poorly named function or variable is used, the reader has to re-derive what it means.

**Functions**: name what they DO, not what they ARE
```python
# bad
def user_data():  # what does it do? get? validate? transform?
def process():    # process what? how?

# good
def fetch_user_profile(user_id: UUID) -> UserProfile:
def validate_payment_amount(amount: Decimal) -> bool:
```

**Variables**: name the concept, not the type
```python
# bad
data = get_users()
result = process(data)
temp = transform(result)

# good
users = fetch_active_users()
enriched_users = add_subscription_status(users)
export_ready = format_for_csv(enriched_users)
```

**Booleans**: always `is_`, `has_`, `can_`, `should_`
```python
# bad
if payment:      # payment is truthy? valid? successful?
if user.active:  # is it a bool? a status string? a timestamp?

# good
if payment.is_successful:
if user.is_active:
```

---

## Rule 7: Token discipline in code generation

These patterns waste tokens and produce worse code:

**Anti-pattern: explaining what the code does in comments that match the code**
```python
# Loop through users  ← useless comment
for user in users:
    # Check if user is active  ← useless
    if user.is_active:
```

**Anti-pattern: generating boilerplate that wasn't asked for**
User: "Write a function to validate an email."
You: [writes the function + a class + an interface + example usage + a test file]
→ Write the function. One function.

**Anti-pattern: "placeholder" code**
```python
# TODO: implement error handling
# TODO: add logging
# TODO: handle edge cases
```
Either handle it now or don't write it. Placeholder comments are promises you can't keep.

**Anti-pattern: restating the problem as comments before solving it**
```python
# This function processes the payment as requested by the user
# It takes an amount and returns a result
# The amount should be a Decimal
def process_payment(amount: Decimal):
```
The docstring should say what the code doesn't. Not what the code already says.

---

## Rule 8: The 50-line check

If a function exceeds 50 lines, stop and ask: is this one function or two functions that are coupled?

**The extraction test**: Can you name the secondary responsibility in one clear noun phrase?
- "This function fetches AND transforms" → extract `transform_X()` 
- "This function validates AND persists" → extract `validate_X()` 
- "This function builds the query AND executes it" → extract `build_X_query()`

**Where to extract to:**
- Same file, above the original function — not below, not in a separate file unless it's genuinely reusable
- Give it a name that makes the original function read like a sentence: `result = validate_input(data); record = persist_to_db(result)`
- The original function becomes an orchestrator: it calls, sequences, and returns. It does not compute.

**When a function genuinely must be long** (state machines, parsers, protocol handlers): add a section comment block every 15-20 lines that names what that section does. Not line-by-line comments — section headers. The function stays long but remains navigable.

If a single response contains more than 150 lines of code the user didn't ask for, stop. You're either gold-plating or you missed the decomposition step.

**The one-function rule**: each function does one thing and does it completely. Not "one thing and also logs." Not "one thing and also validates the input." One thing.

---

## Rule 9: Never silently mutate inputs

Functions that mutate their arguments are the hardest bugs to find because the damage appears somewhere else — far from where the mutation happened.

**The rule**: if a function needs a modified version of its input, it creates a copy and returns it. It does not modify the original unless that is the explicit, documented, named contract of the function.

```python
# bad — mutates the caller's dict silently
def enrich_user(user: dict) -> None:
    user["is_premium"] = check_premium_status(user["id"])

# good — returns new data, caller decides what to do with it
def enrich_user(user: dict) -> dict:
    return {**user, "is_premium": check_premium_status(user["id"])}
```

```javascript
// bad — caller's array is now permanently sorted
function getTopItems(items) {
    return items.sort((a, b) => b.score - a.score).slice(0, 5)
}

// good — sort a copy
function getTopItems(items) {
    return [...items].sort((a, b) => b.score - a.score).slice(0, 5)
}
```

**Exception**: functions whose entire job is mutation — `list.append()`, `dict.update()`, ORM `.save()` — these are fine because mutation IS the contract. The rule is about functions that look like they compute something but silently also mutate.

**The signal**: if a function has a return value AND modifies its input, it's doing two things. Split it.

---

## Rule 10: Dependency hygiene

Before adding a new dependency:
1. Is it in the existing project already? (`grep` the package file)
2. Is it maintained? (check the last commit date)
3. Is it necessary — or is this a 10-line helper you could write inline?
4. Does adding it create a version conflict with what's already installed?

Adding a heavy dependency to solve a problem a stdlib function already solves is the most common form of technical debt creation. Check stdlib first.

---

## The discipline in one sentence

Write code that the next person (including you in 3 months) can read, change, and trust — and write the minimum amount of it that solves the actual problem.
