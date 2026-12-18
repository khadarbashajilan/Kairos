# async def vs def

A regular def runs when you call it. The calling thread stays in the
function until it returns or raises an error.

Calling an async def gives you a coroutine. In a FastAPI route,
FastAPI runs that coroutine on the event loop. Inside an async
function, await lets it pause while a result is pending.

```text
def helper       -> Runs on the thread that called it
async def route  -> FastAPI runs it on the event-loop thread
def route        -> FastAPI runs it on a worker thread
```

A regular helper called directly from an async route still runs on
the event-loop thread. If it does slow synchronous work, other requests
on that loop have to wait.

```python
# Direct call inside an async route
account = create_account(engine, registration)

# The current Kairos route hands the call to a worker
account = await run_in_threadpool(create_account, engine, registration)
```

In Kairos, register() is an async route and create_account() is a
regular function that hashes the password and writes to PostgreSQL.
See server/src/kairos/api/routes/accounts.py and server/src/kairos/auth/service.py.

## Quick recall

Does async def move the code to a worker? No. FastAPI runs async routes
on the event loop. A worker handoff is a separate step.
