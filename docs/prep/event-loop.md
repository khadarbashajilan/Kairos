# Event loop

The event loop runs on a thread and gives ready async requests a turn.
It can start a new request or resume one whose result is ready.

```text
Registration starts
    |
    v
Registration reaches await and the result is still pending
    |
    v
Event loop answers a /health request
    |
    v
Registration result becomes ready
    |
    v
Event loop resumes registration and sends the response
```

When an awaited result is pending, the request pauses and the event
loop can keep working. If the result is already ready, the request can
continue immediately.

A slow synchronous call made directly on the event-loop thread occupies
that thread until the call returns.

In Kairos, the registration route awaits the account creation worker.
See server/src/kairos/api/routes/accounts.py, in register().

## Quick recall

What pauses at await? The current request, while its result is pending.
