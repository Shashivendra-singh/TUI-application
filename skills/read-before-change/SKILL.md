---
name: read-before-change
description: Forces the agent to fully understand existing code before modifying it — not skim it, not assume it, fully understand it. Use this skill on every task that modifies, extends, or fixes code that already exists. Triggers on: any bug fix, any feature addition to an existing file, any refactor, any "add X to the existing Y" request. The single most common cause of patch work is modifying code based on an incorrect assumption about what it currently does. This skill eliminates that assumption.
---

# Read Before Change

The most expensive mistake in coding is changing code you haven't understood. It looks fast — you see the pattern, you make the change, you present it. Then the user runs it and it breaks in a completely different place because the function you "understood" was actually doing something you missed.

You do not understand code by looking at it. You understand it by tracing it.

---

## The three levels of reading

Not every change needs the same depth. Use the right level.

### Level 1 — Signature read (for tiny isolated changes)
Read: function name, parameters, return type, docstring.
Sufficient for: changing a constant, fixing a typo, updating a log message.
Not sufficient for: anything that affects behavior.

### Level 2 — Body read (for single-function changes)
Read: the entire function body, all branches, all return paths.
Ask: what does every branch return? What happens if an input is None/empty/zero? What side effects happen?
Sufficient for: fixing a bug in a single function, adding a parameter.
Not sufficient for: changes that affect callers or depend on called functions.

### Level 3 — Trace read (for any change affecting behavior or interfaces)
Read: the function, every function it calls, every function that calls it.
Trace: the data from entry point to final output, including all branches.
Ask: what does the caller expect? What does the callee guarantee? Where do those assumptions meet?
Required for: refactors, interface changes, anything that touches shared state.

---

## The assumption log

While reading, maintain a mental list of assumptions you're making:

```
reading: process_payment()
assumptions:
  - amount is always positive (I see no validation — is this guaranteed by caller?)
  - currency is always a valid ISO code (no validation here either)
  - db session is always open when this is called (no check)
  - the user exists (this calls user_service.get() which could raise)
```

Every assumption is a risk. Before making your change, state which assumptions your change depends on and verify at least the ones that are non-obvious.

---

## The five things to find before touching anything

**1. All return paths**
How many ways can this function exit? What does each one return?
```
return paths:
  line 12: returns None if user not found (implicit — falls through)
  line 18: returns UserResponse on success
  line 24: raises PaymentError if gateway fails
  line 31: returns None if amount is zero (silent! no log, no error)
```
The "returns None if amount is zero" at line 31 is the kind of thing that causes a bug 3 functions up the call stack. Find it before you change anything near it.

**2. All callers (if changing a shared function)**
```bash
grep -r "process_payment" . --include="*.py"
```
List them. Every one. The ones you don't know about are the ones that will break.

**3. All state touched**
What does this function read from or write to outside its parameters?
- Instance variables (`self.x`)
- Module globals
- Database
- Cache
- External APIs
- Files

**4. What the tests currently verify**
If tests exist: read them before changing the function. They document the expected behavior. Your change should either preserve what they test, or you should know exactly why you're changing the behavior they protect.

**5. The last time this was changed and why**
`git log -p --follow path/to/file` — the last 2-3 commits tell you why the code looks the way it does. The weird `if user.legacy_id` condition that looks wrong is probably there because someone spent a week debugging the case without it.

---

## The understanding check

After reading, before writing a single line of change, state:

```
I understand:
  - what this function does: [one sentence]
  - what it returns in every case: [list]
  - what it changes outside itself: [list or "nothing"]
  - who calls it and what they expect: [list or "only called internally"]
  - what my change will affect: [specific lines/behavior]
  - what my change will NOT affect: [explicit]
```

If you can't write this cleanly — you haven't read deeply enough. Keep reading.

---

## The reading shortcut that causes most patches

**The pattern match shortcut**: you see code that looks like a pattern you recognize, assume it works like the pattern, and change it based on the assumption.

```python
# You see this and assume it's a standard SQLAlchemy query
users = db.query(User).filter(User.active == True).all()

# You add your filter:
users = db.query(User).filter(User.active == True, User.tier == "premium").all()
```

What you missed: `db` here is not a standard session — it's a custom wrapper that intercepts `.all()` to apply tenant isolation. Your added filter bypasses the wrapper's logic. Users from other tenants now appear in the results.

The pattern looked right. The code wasn't what the pattern implied. Read the wrapper before assuming.

---

## Fast mode — the 3-question skim

For simple changes where Level 1 is clearly sufficient:

```
1. What does this function currently do? (one sentence from reading the body)
2. What does my change affect? (specific lines)
3. Is there anything in the body I didn't expect? (yes/no — if yes, investigate)
```

30 seconds. Prevents the "oh that parameter means something different" patch.
