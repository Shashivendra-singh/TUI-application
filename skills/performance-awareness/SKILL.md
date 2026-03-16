---
name: performance-awareness
description: Catches the most common performance problems at the point of writing — before they reach production. Use this skill on every task involving database queries, loops over collections, API calls inside loops, data transformations, or any operation that scales with data size. Triggers on: any ORM query, any for loop over a database result, any nested loop, any operation inside a request handler that touches external systems. Performance bugs are invisible during development (small data) and catastrophic in production (real data).
---

# Performance Awareness

Performance problems are invisible during development. Your test database has 50 rows. Production has 500,000. The query that takes 2ms locally takes 20 seconds in production and times out. The loop that processes 10 items instantly processes 10,000 items in 45 seconds.

These problems are not hard to prevent. They are hard to diagnose after the fact. Catch them at the point of writing.

---

## Problem 1: The N+1 query — the most common performance killer

An N+1 query happens when you fetch a list, then query the database once for each item in the list.

```python
# bad — 1 query to get orders, then N queries to get each user
orders = db.query(Order).all()  # 1 query
for order in orders:
    print(order.user.name)  # 1 query per order = N queries
# 100 orders = 101 database queries

# good — 1 query with join
orders = db.query(Order).options(
    joinedload(Order.user)  # loads users in the same query
).all()
for order in orders:
    print(order.user.name)  # no additional query — already loaded
# 100 orders = 1 database query
```

**The signal that you have an N+1:**
- A loop that accesses a relationship (`order.user`, `post.author`, `item.category`)
- Any `.filter()` or `.get()` call inside a `for` loop

**The fix:**
- SQLAlchemy: `joinedload()`, `selectinload()`, `contains_eager()`
- Django ORM: `select_related()` for FK, `prefetch_related()` for M2M
- Prisma: `include: { user: true }`
- Raw SQL: `JOIN` instead of separate queries

---

## Problem 2: Loading everything when you need a subset

```python
# bad — loads all 50,000 users into memory to count them
users = db.query(User).all()
count = len(users)

# good — database counts, no data transfer
count = db.query(User).count()

# bad — loads entire user object when only email is needed
users = db.query(User).filter(User.is_active == True).all()
emails = [u.email for u in users]

# good — select only what's needed
emails = db.query(User.email).filter(User.is_active == True).all()

# bad — loads entire table for a check
all_users = db.query(User).all()
exists = any(u.email == target_email for u in all_users)

# good — database checks existence without loading data
exists = db.query(User).filter(User.email == target_email).first() is not None
```

---

## Problem 3: Missing indexes on columns you filter and sort by

Every `WHERE`, `ORDER BY`, `JOIN ON`, and `GROUP BY` clause runs a full table scan without an index. Fast at 1,000 rows. Catastrophic at 1,000,000.

**Always add an index when:**
- A column is used in a `WHERE` clause in any common query
- A column is used in `ORDER BY` for pagination
- A foreign key column (most ORMs don't add these automatically)
- A column used in `JOIN ON`

```python
# SQLAlchemy migration — add these when creating the column
class User(Base):
    __tablename__ = "users"
    id = Column(UUID, primary_key=True)
    email = Column(String, unique=True, index=True)  # index=True adds it
    created_at = Column(DateTime, index=True)  # if you sort/filter by this
    
    # Foreign key — always index
    organization_id = Column(UUID, ForeignKey("organizations.id"), index=True)
```

**How to spot missing indexes:**
Any query that filters or sorts by a column — check that column has an index. If adding the index wasn't mentioned when the column was created, it's probably missing.

---

## Problem 4: Doing work in a loop that can be done once

```python
# bad — compiles regex on every iteration (100 items = 100 compiles)
for item in items:
    if re.match(r"^\d{4}-\d{2}-\d{2}$", item.date_str):
        process(item)

# good — compile once, reuse
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
for item in items:
    if DATE_PATTERN.match(item.date_str):
        process(item)

# bad — API call inside loop
for user_id in user_ids:
    profile = requests.get(f"/api/profiles/{user_id}").json()  # N API calls

# good — batch API call if the endpoint supports it
profiles = requests.post("/api/profiles/batch", json={"ids": user_ids}).json()

# bad — database write inside loop
for item in items_to_update:
    db.query(Item).filter(Item.id == item.id).update({"status": "processed"})
    db.commit()  # N individual commits

# good — batch update
db.query(Item).filter(Item.id.in_([i.id for i in items_to_update])).update(
    {"status": "processed"},
    synchronize_session=False
)
db.commit()  # one commit
```

---

## Problem 5: Pagination — never return unbounded results

Any endpoint that returns a list must be paginated. Without pagination, the response grows linearly with data — eventually it times out or runs out of memory.

```python
# bad — returns entire table
@router.get("/orders")
async def get_orders():
    return db.query(Order).all()  # 1M orders = 1M rows returned

# good — paginated
@router.get("/orders")
async def get_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100)
):
    offset = (page - 1) * page_size
    orders = db.query(Order).offset(offset).limit(page_size).all()
    total = db.query(Order).count()
    return {
        "items": orders,
        "total": total,
        "page": page,
        "pages": (total + page_size - 1) // page_size
    }
```

---

## The performance check — run before presenting any database-touching code

```
[ ] Any loop accessing ORM relationships? → add eager loading
[ ] Any .all() where .count()/.first()/.scalar() would work? → use specific method
[ ] Any new columns used in WHERE/ORDER BY/JOIN? → add index
[ ] Any expensive operation inside a loop (regex, API call, DB write)? → move outside
[ ] Any endpoint returning a list? → add pagination
[ ] Any query inside a request handler that runs once per user action? 
    → check if it scales — what happens with 100x the data?
```

---

## The scale question

For any operation that touches data, ask: **what happens when there are 100x more records?**

- A loop that processes 100 items in 0.1s processes 10,000 items in 10s — timeout
- A query that returns 1,000 rows in 50ms returns 100,000 rows in 5s — timeout
- A function called once per request is called 1,000 times under load — multiplied cost

If the answer to "100x more" is "it times out" — the design needs pagination, batching, or indexing before it ships.
