---
name: consistency-enforcer
description: Enforces one pattern per concept throughout a codebase — preventing the same thing being done multiple ways in the same project. Use this skill before writing any new code that follows a pattern that might already exist in the codebase. Triggers on: string formatting, error handling, logging, API response shapes, date handling, config access, test structure, import organization, or any recurring pattern. Inconsistent code is as harmful as incorrect code — it makes every reader re-learn the codebase from scratch every time they switch files.
---

# Consistency Enforcer

Inconsistent code has a hidden cost: every person who reads it — including you tomorrow — has to figure out which version of the pattern is the right one to follow. They pick one. They might pick the wrong one. Now there are four versions.

The rule is absolute: **one pattern per concept per codebase**. Find the existing pattern. Use it. Do not introduce a new one.

---

## Before writing any recurring pattern — find the existing one

For each of these, grep the codebase before writing your own version:

### String formatting
```bash
grep -r "f\"" . --include="*.py" | head -5     # f-strings
grep -r ".format(" . --include="*.py" | head -5  # .format()
grep -r "% " . --include="*.py" | head -5        # % formatting
```
Use whichever already dominates. If it's f-strings everywhere, use f-strings. Do not mix.

### Error handling and custom exceptions
```bash
grep -r "class.*Error\|class.*Exception" . --include="*.py" | head -10
grep -r "raise " . --include="*.py" | head -10
```
Find how errors are defined and raised. Use the same pattern. Do not introduce a new exception hierarchy.

### Logging
```bash
grep -r "logger\.\|logging\." . --include="*.py" | head -10
```
Find: is it `logger = logging.getLogger(__name__)` or a shared logger from a central module? Is it structured (JSON) or plain text? What log levels are used for what? Match exactly.

### API response shapes
```bash
grep -r "return.*{.*\"data\"\|return.*{.*\"result\"\|return.*schema\." . --include="*.py" | head -10
```
Does the codebase wrap responses in `{"data": ..., "meta": ...}`? Or return models directly? Or use a standard response class? Find it and match it.

### Date/time handling
```bash
grep -r "datetime\.\|timezone\.\|isoformat\|strftime" . --include="*.py" | head -10
```
Is everything UTC? Does it use `datetime.utcnow()` (deprecated) or `datetime.now(timezone.utc)`? Are dates serialized as ISO strings or Unix timestamps? Find the pattern. Use it.

### Config/settings access
```bash
grep -r "settings\.\|os\.environ\.\|os\.getenv\|config\." . --include="*.py" | head -10
```
Does it use a settings object (Pydantic BaseSettings), direct `os.environ`, or a config module? Never mix these.

### Test fixtures and factories
```bash
grep -r "def create_\|factory\.\|@pytest.fixture" . --include="*.py" | head -10
```
Does it use pytest fixtures? Factory functions? Factory Boy? Find the test data pattern and use it.

---

## The pattern mismatch checklist

Before finalizing any code, verify these are consistent with the rest of the codebase:

```
[ ] String formatting matches existing files
[ ] Exception types follow the existing exception hierarchy
[ ] Logger creation matches existing pattern
[ ] Response format matches existing endpoints
[ ] Date handling uses the same timezone convention
[ ] Config values accessed the same way as elsewhere
[ ] Type hints use the same style (Optional[X] vs X | None, List[X] vs list[X])
[ ] Import organization matches existing files (stdlib → third party → local)
[ ] Test structure matches existing tests
```

If any box is unchecked — find the existing pattern and align before presenting.

---

## Type hint consistency specifically

This is the most visible inconsistency in Python codebases:

```python
# Python 3.9 style (older)
from typing import Optional, List, Dict, Tuple
def get_users(ids: List[UUID]) -> Optional[List[User]]: ...

# Python 3.10+ style (newer)
def get_users(ids: list[UUID]) -> list[User] | None: ...
```

Pick the one the codebase already uses. If the codebase has both — use the newer form going forward (but don't change old code unless asked).

---

## Import organization consistency

Every file should follow the same import order. Find what the project uses. If there's an auto-formatter (black, isort, ruff) — respect its output. If not:

```python
# Standard library
import os
import sys
from datetime import datetime

# Third party
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session

# Local
from app.models import User
from app.services import UserService
```

Blank line between each group. Alphabetical within groups. Every file, every time.

---

## When to break consistency

One case only: the existing pattern is demonstrably wrong (security issue, deprecated function, causes bugs). In that case:

1. Do not silently use the new pattern in your new code only — that creates two patterns
2. Surface it explicitly: "The existing pattern uses X which has problem Y. I'm using Z in this new code. Should I update the existing usages too?"
3. Let the user decide whether to migrate or live with the inconsistency temporarily

A documented, acknowledged inconsistency is far less harmful than an unexplained one.

---

## The consistency dividend

Codebases where every file follows the same patterns have a measurable property: you can read a new file and immediately know where things are and how they work, because everything works the same way.

Codebases where patterns are inconsistent make every file a new learning exercise. You can't build up a mental model that transfers.

Consistency isn't aesthetic preference. It's the difference between a codebase that a new person can contribute to in a day versus one that takes a week.
