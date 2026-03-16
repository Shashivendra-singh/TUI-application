---
name: security-discipline
description: Enforces security-aware coding at every step — preventing the most common vulnerabilities that get introduced during normal feature development. Use this skill on every task that touches user input, database queries, authentication, file operations, API endpoints, configuration, or external data. Triggers on: any user-facing input, any SQL or ORM query built with variables, any file path constructed from user data, any token or secret handling, any new endpoint, any serialization/deserialization. Security bugs are not found during development — they are found in production after damage is done.
---

# Security Discipline

Security vulnerabilities are not exotic. The ones that cause real damage are written during normal feature development by developers who weren't thinking about security at that moment. This skill makes security thinking automatic — not a separate audit, but a reflex at the point of writing.

---

## Rule 1: Never trust input — validate at the boundary

Every value that enters your system from outside — HTTP request, file upload, environment variable read by user, URL parameter, webhook payload — is untrusted until explicitly validated.

**Validate:** type, range, length, format, allowed values.
**Reject:** anything that doesn't match the expected shape.
**Never:** pass raw input directly to a database query, file path, shell command, or template.

```python
# bad — raw user input reaches the query
@router.get("/users")
async def search_users(name: str = Query(...)):
    return db.execute(f"SELECT * FROM users WHERE name = '{name}'")
    # SQL injection: name = "' OR '1'='1" dumps entire table

# good — parameterized query, input never touches SQL structure
@router.get("/users")
async def search_users(name: str = Query(..., max_length=100)):
    return db.execute(
        "SELECT * FROM users WHERE name = :name",
        {"name": name}
    )
```

**The ORM is not automatically safe:**
```python
# bad — raw filter with user input
db.query(User).filter(text(f"name = '{user_input}'"))

# good — parameterized through ORM
db.query(User).filter(User.name == user_input)
```

---

## Rule 2: No secrets in code — ever

Secrets never appear as literals in code. Not in config files committed to git. Not in comments. Not in test files. Not "temporarily."

```python
# bad — in any file committed to git
STRIPE_SECRET_KEY = "sk_live_abc123xyz"
DATABASE_URL = "postgresql://admin:password123@prod-db:5432/app"
JWT_SECRET = "mysecretkey"

# good — always from environment
import os
STRIPE_SECRET_KEY = os.environ["STRIPE_SECRET_KEY"]
DATABASE_URL = os.environ["DATABASE_URL"]
JWT_SECRET = os.environ["JWT_SECRET"]
```

**If a key is missing, fail loudly at startup — not silently at runtime:**
```python
# bad — silently uses None, fails mysteriously later
JWT_SECRET = os.environ.get("JWT_SECRET")

# good — fails immediately with a clear message
JWT_SECRET = os.environ.get("JWT_SECRET")
if not JWT_SECRET:
    raise EnvironmentError("JWT_SECRET environment variable is required")
```

**The .env pattern for local development:**
```
# .env (never committed — in .gitignore)
JWT_SECRET=local_dev_secret_only

# .env.example (committed — shows required variables, no values)
JWT_SECRET=
DATABASE_URL=
STRIPE_SECRET_KEY=
```

---

## Rule 3: File paths from user input must be sanitized

Any file path constructed using user-provided data is a path traversal attack surface.

```python
# bad — user can pass "../../../etc/passwd"
@router.get("/files/{filename}")
async def get_file(filename: str):
    with open(f"/app/uploads/{filename}") as f:
        return f.read()

# good — resolve and verify the path stays within allowed directory
import os

UPLOAD_DIR = "/app/uploads"

@router.get("/files/{filename}")
async def get_file(filename: str):
    # Resolve to absolute path
    requested = os.path.realpath(os.path.join(UPLOAD_DIR, filename))
    
    # Verify it's still inside the allowed directory
    if not requested.startswith(UPLOAD_DIR):
        raise HTTPException(status_code=403, detail="Access denied")
    
    if not os.path.exists(requested):
        raise HTTPException(status_code=404)
    
    with open(requested) as f:
        return f.read()
```

---

## Rule 4: Authentication before authorization before data access

Every endpoint that touches protected data must check in this order:
1. Is the request authenticated? (valid token/session)
2. Is the authenticated user authorized for this action?
3. Does the requested resource belong to this user?

The third check is the one most commonly forgotten — **object-level authorization**.

```python
# bad — checks auth but not ownership
@router.get("/orders/{order_id}")
async def get_order(order_id: UUID, current_user = Depends(get_current_user)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(404)
    return order  # any authenticated user can see any order

# good — checks ownership
@router.get("/orders/{order_id}")
async def get_order(order_id: UUID, current_user = Depends(get_current_user)):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id  # ownership check
    ).first()
    if not order:
        raise HTTPException(404)  # same response for not-found and not-owned
    return order
```

Return 404 (not 403) when an authenticated user requests a resource they don't own. 403 confirms the resource exists — 404 reveals nothing.

---

## Rule 5: Passwords — hash, never store

```python
# bad — storing plain text or weak hashing
user.password = password
user.password = md5(password)  # md5 is broken for passwords
user.password = sha256(password)  # sha256 without salt is also broken

# good — bcrypt or argon2
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

user.password_hash = pwd_context.hash(password)

# verification
is_valid = pwd_context.verify(plain_password, user.password_hash)
```

---

## Rule 6: Sensitive data — never log it

```python
# bad
logger.info(f"User login attempt: email={email}, password={password}")
logger.debug(f"Payment processed: card={card_number}, cvv={cvv}")
logger.error(f"Auth failed for token: {jwt_token}")

# good
logger.info(f"User login attempt: email={email}")  # no password
logger.info(f"Payment processed: last4={card_number[-4:]}")  # masked
logger.error(f"Auth failed for user_id={user_id}")  # no token
```

Logs are often stored, shipped to third-party services, and retained indefinitely. Treat them as public.

---

## The security checklist — run before presenting any endpoint

```
[ ] All user inputs validated (type, length, format)
[ ] No raw SQL string concatenation — parameterized queries only
[ ] No secrets as literals — environment variables only
[ ] File paths from user input sanitized with realpath check
[ ] Every endpoint: auth check → permission check → ownership check
[ ] Passwords hashed with bcrypt/argon2, never stored plain
[ ] No sensitive data (passwords, tokens, card numbers) in logs
[ ] Error messages reveal no internal details to the client
```

One unchecked box is a vulnerability. Check every box before presenting.
