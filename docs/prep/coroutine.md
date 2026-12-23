# Coroutine

Calling a function declared with async def creates a coroutine object.
That object represents one call and can be run by the event loop.

```python
async def get_number():
    return 42

async def example():
    pending = get_number()        # Create a coroutine object
    result = await pending       # Run it and get 42
    return result
```

Calling get_number() creates the object. Its body starts when it is
awaited or when the event loop runs it as part of a scheduled task.

```text
Call an async function
    |
    v
Coroutine object created
    |
    v
Await it or schedule it as a task
    |
    v
Coroutine runs
    |
    +--> If an awaited result is pending, pause and resume when ready
    |
    v
Return the result
```

## In Kairos

FastAPI runs the register() coroutine for the incoming request.
Inside it, the worker thread runs the regular create_account()
function. If the worker is still busy, the registration coroutine
pauses at await. It resumes after the worker returns the account.

```text
Event loop runs register()
    |
    v
await run_in_threadpool(create_account, engine, registration)
    |
    +--> Worker thread runs create_account()
    |
    v
register() resumes with the account
```

See server/src/kairos/api/routes/accounts.py, in register().

## Quick recall

What do you get when you call an async def function? A coroutine object.
When does its body start? When it is awaited or run as a scheduled task.
