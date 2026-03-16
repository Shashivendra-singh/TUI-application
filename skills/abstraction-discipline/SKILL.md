---
name: abstraction-discipline
description: Prevents both over-abstraction (unnecessary indirection, premature generalization) and under-abstraction (copy-pasted logic, hardcoded repetition). Use this skill whenever writing new functions, classes, or modules — especially when the agent feels the urge to "make it reusable" or when it's about to copy a block of logic a second time. Triggers on: writing a base class, adding a parameter to make something "more flexible", creating a utility function, or writing logic that already exists elsewhere. Messy code is often not bad logic — it's logic at the wrong level of abstraction.
---

# Abstraction Discipline

Two failure modes produce messy code. Both come from abstracting at the wrong moment.

**Under-abstraction**: the same logic copy-pasted in 3 places. Change it once, forget the other two. Bugs diverge. Nobody knows which copy is canonical.

**Over-abstraction**: a `BaseEntityManagerFactoryInterface` that wraps a dict. Nobody can read it. Every change requires understanding 4 levels of indirection before touching anything.

The rule is simple but requires judgment: **abstract at the second repetition, not before**.

---

## The Rule of Three

**Once**: write it inline. No abstraction.
**Twice**: note the duplication. Still don't abstract yet — you don't know the shape.
**Three times**: now you know the pattern. Extract it.

```python
# first time — just write it
response = requests.post(url, json=payload, headers={"Authorization": f"Bearer {token}"})

# second time — you see the pattern but don't know if it's really the same
# still write it inline, make a mental note

# third time — you now know what varies (url, payload) and what's fixed (auth header)
# NOW extract:
def call_api(url: str, payload: dict) -> dict:
    response = requests.post(url, json=payload, headers={"Authorization": f"Bearer {token}"})
    response.raise_for_status()
    return response.json()
```

Extracting after three uses means the abstraction matches the real pattern — not a guess about what the pattern might be.

---

## Over-abstraction signals

Stop and simplify if you see yourself:

**Creating a class for something that should be a function**
```python
# over-abstracted
class EmailValidator:
    def __init__(self, email: str):
        self.email = email
    def validate(self) -> bool:
        return "@" in self.email and "." in self.email.split("@")[1]

# correct — it's a function
def is_valid_email(email: str) -> bool:
    return "@" in email and "." in email.split("@")[1]
```

**Adding parameters to handle cases that don't exist yet**
```python
# over-abstracted — the send_sms parameter doesn't exist as a requirement
def notify_user(user, message, send_email=True, send_sms=False, send_push=False):
    ...

# correct — implement what's needed now
def send_email_notification(user, message):
    ...
```

**Building a registry/factory for one type**
```python
# over-abstracted for one concrete implementation
class PaymentProcessorFactory:
    _processors = {}
    @classmethod
    def register(cls, name, processor): ...
    @classmethod
    def get(cls, name): ...

# correct — just use the processor
processor = StripeProcessor(api_key=settings.STRIPE_KEY)
```

**Inheritance where composition would be 5 lines**
```python
# over-abstracted — base class exists only to share two methods
class BaseRepository:
    def get_by_id(self, id): ...
    def save(self, entity): ...

class UserRepository(BaseRepository): ...
class OrderRepository(BaseRepository): ...

# often correct — just two simple classes, each with their methods
# only use inheritance if the IS-A relationship is real
```

---

## Under-abstraction signals

Extract immediately if you see yourself:

**Copying a block of logic**
```python
# under-abstracted — same validation logic in two places
def create_user(data):
    if not data.get("email") or "@" not in data["email"]:
        raise ValidationError("Invalid email")
    ...

def update_user(user_id, data):
    if not data.get("email") or "@" not in data["email"]:
        raise ValidationError("Invalid email")  # ← COPIED
    ...

# correct — extract once
def validate_email(email: str | None) -> None:
    if not email or "@" not in email:
        raise ValidationError("Invalid email")
```

**Building the same data structure in multiple places**
```python
# under-abstracted — audit log dict built inline everywhere
# in user service:
audit_log = {"user_id": user.id, "action": "login", "timestamp": now(), "ip": request.client.host}

# in payment service:
audit_log = {"user_id": user.id, "action": "payment", "timestamp": now(), "ip": request.client.host}

# correct — one builder
def build_audit_entry(user_id: UUID, action: str, ip: str) -> dict:
    return {"user_id": user_id, "action": action, "timestamp": now(), "ip": ip}
```

**Hardcoding a decision that's made in multiple places**
```python
# under-abstracted — premium check scattered everywhere
if user.tier == "premium":   # in service A
if user.tier == "premium":   # in service B
if user.tier == "premium":   # in middleware

# correct — one authoritative check
def is_premium(user: User) -> bool:
    return user.tier == "premium"
# or add it as a property to the User model
```

---

## The abstraction quality test

A good abstraction:
- Has a name that describes what it does without reading its implementation
- Has fewer parameters than the code it replaced
- Makes the calling code read more clearly than before
- Can be tested in complete isolation

A bad abstraction:
- Requires reading its implementation to understand what it does
- Has more parameters than the code it replaced
- Makes the calling code harder to follow
- Requires the same setup as the code it replaced to test

If your abstraction fails these tests — it's not an abstraction. It's just indirection. Remove it.

---

## The abstraction naming rule

An abstraction that can't be named clearly doesn't have a clear purpose.

```
# can't name it → don't extract it yet
def do_stuff(user, data, mode=None, extra=None):
    ...

# clear name → real abstraction
def apply_discount(order: Order, discount_code: str) -> Order:
    ...
```

If you're writing a function and struggling to name it, that's the signal: the function is doing more than one thing, or the abstraction boundary is in the wrong place. Rename before you finalize. If you still can't name it — restructure.
