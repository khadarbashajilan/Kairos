# Thread pool

A worker thread is a separate thread inside the same server process.
A thread pool keeps workers available to reuse across jobs.

```text
Event-loop thread                         Worker thread
-----------------                         -------------
Start registration
Hand off create_account() --------------> Run create_account()
Pause registration at await               Hash password and save account
Answer a health request                   Wait for PostgreSQL if needed
Resume registration <-------------------- Return saved account
Send registration response                Available for another job
```

```python
from starlette.concurrency import run_in_threadpool

account = await run_in_threadpool(create_account, engine, registration)
```

run_in_threadpool receives the function and its arguments. Pass
create_account without parentheses so the worker can call it.

run_in_threadpool hands off the work. await lets the route pause while
the result is pending. The browser waits for the registration response.

See server/src/kairos/api/routes/accounts.py, in register().

## Quick recall

What sends the work to the worker? run_in_threadpool.
What lets the route wait without occupying the event loop? await.
