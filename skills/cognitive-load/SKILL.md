---
name: cognitive-load
description: Enforces measurable limits on code complexity — nesting depth, condition length, function length, and parameter count — that directly control how hard the code is to read and understand. Use this skill on every function being written or reviewed. Triggers on: any function with more than 2 levels of nesting, any condition with more than 2 parts, any function with more than 4 parameters, any code that requires re-reading to understand. "Messy code" is almost always high cognitive load code — code that requires holding too many things in working memory at once to understand what it does.
---

# Cognitive Load

Cognitive load is the amount of information a reader has to hold in their head simultaneously to understand a piece of code. High cognitive load code isn't necessarily wrong — it's just hard to read, hard to debug, and hard to change without breaking something.

Most "messy" code isn't complicated. It's just written in a way that makes it feel complicated. These rules make that measurable and fixable.

---

## Rule 1: Maximum nesting depth — 2 levels

Every level of nesting adds cognitive load. At 4 levels deep, most readers have lost track of which condition they're inside.

```python
# bad — 4 levels of nesting
def process_order(order):
    if order:
        if order.user:
            if order.user.is_active:
                if order.items:
                    for item in order.items:
                        if item.in_stock:
                            process_item(item)

# good — early returns flatten the nesting
def process_order(order):
    if not order or not order.user:
        return
    if not order.user.is_active:
        return
    if not order.items:
        return
    
    for item in order.items:
        if item.in_stock:
            process_item(item)
```

**The early return / guard clause pattern** is the primary tool for reducing nesting. Every `if not X: return` at the top of a function removes one level of nesting for everything below it.

**The extraction pattern** is the secondary tool. If you can't use early returns, extract the inner logic:
```python
def process_order(order):
    if not is_processable(order):
        return
    process_items(order.items)

def is_processable(order) -> bool:
    return order and order.user and order.user.is_active and order.items

def process_items(items):
    for item in items:
        if item.in_stock:
            process_item(item)
```

**Hard limit: 3 levels absolute maximum.** If you're at 3 levels, the code needs refactoring. No exceptions.

---

## Rule 2: Maximum condition complexity — 2 parts

A condition with more than 2 parts requires the reader to evaluate a boolean expression in their head. Every additional part doubles the mental effort.

```python
# bad — 4-part condition
if user.is_active and user.tier == "premium" and not user.is_suspended and order.total > 0:
    apply_discount(order)

# good — named condition
def is_eligible_for_discount(user, order) -> bool:
    return (
        user.is_active
        and user.tier == "premium"
        and not user.is_suspended
        and order.total > 0
    )

if is_eligible_for_discount(user, order):
    apply_discount(order)
```

The named function does two things: reduces the condition to one part, and names what the condition MEANS. "Is eligible for discount" communicates intent. The raw boolean expression does not.

**For complex boolean logic — named variables:**
```python
# bad
if (a and b) or (c and not d) or (e and f and g):
    ...

# good
first_case = a and b
second_case = c and not d
third_case = e and f and g

if first_case or second_case or third_case:
    ...
```

**Hard limit: 3 parts in one condition, never more.** More than 3: extract to a named function or split into named variables.

---

## Rule 3: Maximum function parameters — 4

Every parameter is a fact the caller must know and provide. More than 4 parameters is a signal the function is doing too much, or that related parameters should be grouped into an object.

```python
# bad — 7 parameters
def send_email(
    to_address: str,
    from_address: str,
    subject: str,
    body: str,
    cc: list = None,
    bcc: list = None,
    reply_to: str = None
):

# good — group related params into a data class
@dataclass
class EmailMessage:
    to: str
    subject: str
    body: str
    cc: list = field(default_factory=list)
    bcc: list = field(default_factory=list)
    reply_to: str = None

def send_email(message: EmailMessage, from_address: str):
```

**Flag parameters are a special case.** A boolean parameter that changes what the function does is a sign the function does two things:

```python
# bad — flag parameter
def get_users(include_inactive: bool = False):
    if include_inactive:
        return db.query(User).all()
    return db.query(User).filter(User.is_active == True).all()

# good — two functions
def get_active_users() -> list[User]:
    return db.query(User).filter(User.is_active == True).all()

def get_all_users() -> list[User]:
    return db.query(User).all()
```

**Hard limit: 5 parameters absolute maximum.** At 5, group the related ones. At 6+, the function is doing too much — split it.

---

## Rule 4: Name every non-obvious expression

Any expression that requires thinking to understand what it computes should be named.

```python
# bad — reader must compute this mentally
if len(users) > 0 and users[0].created_at > datetime.now() - timedelta(days=30):
    send_welcome_email(users[0])

# good — named
has_users = len(users) > 0
newest_user = users[0] if has_users else None
is_recent_signup = newest_user and newest_user.created_at > datetime.now() - timedelta(days=30)

if is_recent_signup:
    send_welcome_email(newest_user)
```

**The test**: if you have to re-read an expression to understand it, name it.

---

## Rule 5: Positive conditions before negative

Negative logic adds cognitive load because the brain has to flip it.

```python
# bad — double negative
if not user.is_not_active:
    ...

# bad — negative first
if not is_valid(data):
    raise ValidationError()
else:
    process(data)

# good — positive first
if is_valid(data):
    process(data)
else:
    raise ValidationError()
```

**The guard clause exception**: when the entire purpose of a check is to exit early, negative-first is correct:
```python
# correct — guard clause
if not is_valid(data):
    raise ValidationError()

process(data)  # only reached if valid
```

---

## The cognitive load audit

Before presenting any function longer than 20 lines, quickly audit:

```
Nesting depth:   [count] — max 2 (3 absolute max)
Condition parts: [count per condition] — max 2 (3 absolute max)  
Parameters:      [count] — max 4 (5 absolute max)
Named expressions: [did I name the non-obvious ones?]
```

If any number is over the limit — refactor before presenting. Not because it won't work, but because in 3 months neither you nor anyone else will be able to read it without 10 minutes of effort.

---

## The readability test

After writing a function, read it once top to bottom without looking at any other code.

Did you understand it completely from that one read? If yes — good cognitive load. If you had to re-read a line, or had to remember what a variable meant, or had to count nesting levels — that's the spot to fix.

Code is written once. It's read dozens of times. Optimize for reading.
