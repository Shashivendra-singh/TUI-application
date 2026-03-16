---
name: layering-discipline
description: Enforces strict separation between code layers — routing, business logic, data access, and presentation must not bleed into each other. Use this skill on every coding task in a layered codebase (any web app, API, service, or application with more than one architectural layer). Triggers on: writing route handlers, service functions, repository functions, model methods, or any code that touches more than one layer. The most common source of messy, untestable, change-resistant code is layer bleeding — where SQL lives in the route handler, business rules live in the model, and presentation logic lives in the service. This skill prevents that.
---

# Layering Discipline

The most unmaintainable code isn't complicated code — it's code where you can't change one thing without changing five others. That happens when layers bleed into each other. A database query in a route handler. A business rule in a model. An HTTP response format in a service.

Each layer has one job. One. This skill enforces that.

---

## The standard layer stack

These layers exist in almost every web application. Know where each piece of code belongs before writing it.

```
Request → [Router/Controller] → [Service/Use Case] → [Repository/Data Access] → [Database]
                ↓                       ↓                        ↓
          HTTP concerns          Business logic            Data concerns
          (parsing,              (rules, validation,       (queries, ORM,
          auth, routing,         orchestration,            transactions,
          response format)       decisions)                caching)
```

---

## What belongs in each layer

### Router / Controller
**Belongs here:**
- Parsing the request (path params, query params, request body)
- Auth/permission checks (via middleware or explicit call)
- Calling one service function
- Mapping the service result to an HTTP response
- Error-to-HTTP-status mapping

**Does NOT belong here:**
- Database queries — any SQL, ORM query, or `.filter()` call
- Business rules — "can this user do this?", "is this amount valid?"
- Data transformation beyond what's needed for the response shape
- Any logic that would need to be duplicated if this same operation were triggered from a background job

```python
# bad — database query in router
@router.get("/users/{user_id}/orders")
async def get_orders(user_id: UUID, db: Session = Depends(get_db)):
    orders = db.query(Order).filter(
        Order.user_id == user_id,
        Order.status != "cancelled"
    ).all()  # ← DATABASE LOGIC IN ROUTER
    return [{"id": o.id, "total": o.total} for o in orders]

# good — router calls service, service owns the logic
@router.get("/users/{user_id}/orders")
async def get_orders(user_id: UUID, svc: OrderService = Depends()):
    return await svc.get_active_orders(user_id)
```

### Service / Use Case
**Belongs here:**
- Business rules and decisions
- Orchestrating multiple repository calls
- Validation that involves business logic (not just type checking)
- Authorization that involves domain knowledge ("can premium users only?")
- Transaction boundaries
- Side effects (sending emails, publishing events) — called here, not implemented here

**Does NOT belong here:**
- Raw SQL or ORM queries — delegate to repository
- HTTP concepts (status codes, headers, request/response objects)
- Presentation formatting (don't build the response dict here)

```python
# bad — service builds HTTP response dict
class OrderService:
    async def get_active_orders(self, user_id: UUID):
        orders = await self.repo.find_by_user(user_id)
        # ← PRESENTATION LOGIC IN SERVICE
        return [{"id": str(o.id), "total": f"${o.total:.2f}"} for o in orders]

# good — service returns domain objects, router formats
class OrderService:
    async def get_active_orders(self, user_id: UUID) -> list[Order]:
        return await self.repo.find_active_by_user(user_id)
```

### Repository / Data Access
**Belongs here:**
- All database queries
- ORM calls
- Cache reads/writes
- Raw SQL
- Transaction management (begin/commit/rollback)
- Mapping between database rows and domain objects

**Does NOT belong here:**
- Business rules — "only return orders if user is premium" is business logic, not data logic
- Any service orchestration
- HTTP concepts

```python
# bad — business rule in repository
class OrderRepository:
    async def find_for_user(self, user_id: UUID, user_tier: str):
        if user_tier != "premium":  # ← BUSINESS RULE IN REPOSITORY
            return []
        return await self.db.query(Order).filter(Order.user_id == user_id).all()

# good — repository just fetches, service decides
class OrderRepository:
    async def find_active_by_user(self, user_id: UUID) -> list[Order]:
        return await self.db.query(Order).filter(
            Order.user_id == user_id,
            Order.status == "active"
        ).all()
```

### Model / Domain Object
**Belongs here:**
- Field definitions
- Computed properties that are purely derived from the model's own fields
- Simple validation of field-level constraints
- `__repr__`, `__eq__`, serialization helpers

**Does NOT belong here:**
- Database queries (`User.objects.filter(...)` in the model body)
- Business rules that involve other models
- Service orchestration
- HTTP concepts

---

## The bleed detection test

Before writing any function, ask: "If I needed to call this same logic from a background job (not an HTTP request), could I?"

- If yes → it belongs in the service layer. The service is reusable.
- If no (because it reads from `request`, uses HTTP status codes, or returns response dicts) → it's in the wrong layer.

The background job test catches 90% of layer bleeding. Business logic should be callable from anywhere — not just from HTTP handlers.

---

## The testability signal

Layer bleeding makes code untestable. If testing a service function requires:
- Starting an HTTP server
- Creating request/response objects
- Setting up HTTP middleware

→ The service has leaked into the router layer. Pull it back.

If testing a repository function requires:
- Mocking a business rule
- Knowing what tier a user is

→ The repository has a business rule in it. Pull it out.

Clean layers = testable in isolation. If you can't test it without setting up everything else, the layers are bleeding.

---

## Quick reference: where does this code go?

| Code | Layer |
|---|---|
| `db.query(User).filter(...)` | Repository |
| `if user.tier == "premium"` | Service |
| `return JSONResponse(status_code=404)` | Router |
| `order.total * 0.1` (tax calculation) | Service |
| `f"${amount:.2f}"` (display formatting) | Router or schema |
| `session.commit()` | Repository |
| `await email_service.send(...)` | Service (call), Email service (implement) |
| `request.headers["Authorization"]` | Router / middleware |
