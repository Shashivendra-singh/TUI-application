---
name: async-discipline
description: Enforces correct async and concurrency patterns — preventing the class of bugs that look fixed but aren't, because the failure is timing-dependent. Use this skill on every task involving async/await, threads, goroutines, promises, concurrent requests, shared state, or background jobs. Triggers on: any use of async, await, threading, multiprocessing, concurrent.futures, asyncio, setTimeout, Promise, goroutine, channel, mutex, or any task that involves "running things in parallel" or "in the background". Async bugs are the most expensive class of bug — they pass local tests, appear randomly in production, and take hours to reproduce.
---

# Async Discipline

Async bugs are the most expensive bugs you can write. They pass every test you write for them, appear randomly in production under load, are nearly impossible to reproduce reliably, and take hours or days to diagnose. They are also almost entirely preventable if you follow the rules before writing async code — not after debugging it.

---

## The five async rules that prevent 90% of async bugs

### Rule 1: Never share mutable state across async boundaries without a lock

Any variable that can be written by more than one coroutine/thread/goroutine is a data race waiting to happen.

```python
# race condition — two coroutines can read-modify-write counter simultaneously
counter = 0

async def increment():
    global counter
    counter += 1  # NOT atomic — read, add, write are three separate operations

# correct — use asyncio.Lock for shared mutable state
counter = 0
lock = asyncio.Lock()

async def increment():
    global counter
    async with lock:
        counter += 1
```

Before writing any async function: list every variable it reads or writes that exists outside its own scope. Every one of those is a potential data race. Every one needs either a lock or to be made immutable.

### Rule 2: Never mix sync blocking calls inside async functions

A blocking call inside an async function blocks the entire event loop — not just the current coroutine. Every other coroutine waiting to run is frozen until the blocking call returns.

```python
# blocks the event loop — all other requests freeze during this call
async def get_user(user_id: UUID):
    import requests  # sync HTTP library
    response = requests.get(f"https://api.example.com/users/{user_id}")  # BLOCKS
    return response.json()

# correct — use async HTTP
async def get_user(user_id: UUID):
    async with httpx.AsyncClient() as client:
        response = await client.get(f"https://api.example.com/users/{user_id}")
    return response.json()
```

**Common blocking calls hidden inside async code:**
- `requests.get()` → use `httpx` or `aiohttp`
- `time.sleep()` → use `await asyncio.sleep()`
- `open()` and file reads → use `aiofiles` or run in executor
- `subprocess.run()` → use `asyncio.create_subprocess_exec()`
- Any synchronous database driver → use async driver or `run_in_executor`

### Rule 3: Never fire-and-forget without handling the result

```python
# fire and forget — exceptions silently disappear
asyncio.create_task(send_notification(user_id))

# correct — name the task and handle exceptions
async def send_notification_safe(user_id: UUID):
    try:
        await send_notification(user_id)
    except Exception as e:
        logger.error(f"Notification failed for {user_id}: {e}")
        # decide: retry? store for later? alert?

task = asyncio.create_task(send_notification_safe(user_id))
# if you need to await it later, keep the reference
```

Any `create_task()`, `asyncio.ensure_future()`, or background job that isn't awaited must have its own error handling. Unhandled exceptions in tasks disappear silently in most frameworks.

### Rule 4: Await every coroutine — missing await is a silent bug

```python
# this looks correct — it isn't. process() is a coroutine, never executed.
result = process(data)  # returns a coroutine object, not the result

# correct
result = await process(data)
```

Python's type checker catches this if you use `mypy` or `pyright`. In JS/TS, `Promise<T>` not being awaited is also caught by TypeScript. Enable these checks. Missing `await` produces `[object Promise]` as a value or silent no-ops, not errors.

### Rule 5: Use timeouts on every external call

Any await on an external system — network call, database query, cache read — must have a timeout. Without a timeout, a slow service hangs your coroutine forever, consuming memory and connection pool slots.

```python
# hangs forever if the service is slow
response = await client.get(url)

# correct — always set a timeout
async with asyncio.timeout(5.0):  # Python 3.11+
    response = await client.get(url)

# or
response = await asyncio.wait_for(client.get(url), timeout=5.0)
```

Default timeout values: 5s for API calls, 30s for database queries, 60s for file operations. Adjust based on SLOs. Never: no timeout.

---

## The async code review checklist

Before presenting any async code, verify:

```
[ ] Every shared mutable variable has a lock or is immutable
[ ] No sync blocking calls inside async functions (requests, time.sleep, open)
[ ] Every create_task / background job has error handling
[ ] Every coroutine call has await in front of it
[ ] Every external call has a timeout
[ ] Connection pools are sized appropriately (not creating a new client per request)
[ ] Context managers used for resources (async with, not manual open/close)
```

---

## The subtle async bugs that look like something else

**"It works in testing but fails under load"**
Almost always: shared mutable state without a lock. Tests run sequentially, production runs concurrently.

**"It works the first time but fails on retry"**
Almost always: a connection or resource that wasn't properly closed, or state that wasn't reset between calls.

**"Random 500 errors with no exception in logs"**
Almost always: a fire-and-forget task that raised an exception that was swallowed.

**"The operation seems to succeed but the data isn't there"**
Almost always: a missing await — the coroutine was created but never executed.

**"Memory grows slowly over time"**
Almost always: tasks created but not awaited and not garbage collected, or connection pools not being returned.

---

## For JavaScript/TypeScript specifically

```typescript
// Promise.all for parallel independent operations
const [user, orders] = await Promise.all([
    fetchUser(userId),
    fetchOrders(userId)
]);

// NOT sequential awaits when operations are independent
const user = await fetchUser(userId);     // waits
const orders = await fetchOrders(userId); // then waits — 2x slower

// Always handle Promise.all rejections
try {
    const results = await Promise.all([op1(), op2()]);
} catch (error) {
    // if ANY promise rejects, this catches it
    // use Promise.allSettled() if you want all results regardless of failure
}
```

---

## The async discipline summary

Write async code with the assumption that everything will run concurrently with everything else, at the worst possible time, on the slowest possible network, with the most unlucky interleaving. Design for that. The "happy path" async code is easy. The code that handles the race, the timeout, the dropped connection, the fire-and-forgot exception — that's what ships.
