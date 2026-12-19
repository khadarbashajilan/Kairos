# Proving transaction behavior

## Choose the fixture by connection ownership

For a service accepting an ORM Session, SQLAlchemy 2.x supports binding the session to a test connection inside an outer transaction with `join_transaction_mode="create_savepoint"`. Close the session and roll back the outer transaction during teardown. This is useful for isolated single-connection tests, including code that calls Session.commit(). It cannot prove that another connection sees a real commit. Independently opened connections escape that fixture. [SQLAlchemy test-suite transaction recipe](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html#joining-a-session-into-an-external-transaction-such-as-for-test-suites)

For request-owned engines, cross-connection visibility, workers, and races, let the application commit normally in a migrated disposable database. Allocate data per case and isolate parallel workers by database or schema where supported. Ensure every connection gets the intended schema. Clean up committed fixtures by their own IDs or discard the isolated database after all clients shut down. Never truncate tables another test or application may be using.

## Worked case: a failed transfer

Suppose a transfer contract guarantees that debit, credit, and ledger entry commit atomically. Seed two accounts and record their starting balances and ledger entries in a committed setup transaction.

1. First prove a valid transfer changes both balances by the specified amount and creates one ledger entry.
2. Arrange for a later statement to fail through a real supported constraint or a narrowly scoped failure injection at the ledger append boundary. Pick a point after the debit SQL has executed or flushed. A front-door validation failure cannot establish rollback here.
3. Issue the transfer and assert the documented error. Confirm the injected failure point was reached.
4. Once the operation exits its transaction, open a fresh reader and compare both balances and ledger entries to the original values. Check the project's outbox or external-effect boundary if delivery is part of the promise.

A fake raising from Session.commit() before any SQL executes only tests the caller's error handling. A successful response built from RETURNING or a flushed ORM instance alone also leaves durability unverified.

## Worked case: two reservations for the last seat

Under a contract with one seat and a conflict for the loser, seed capacity one and commit it. Give each actor its own client, transaction, and SQLAlchemy session and ensure the pool can serve both simultaneously.

- Coordinate the actors with bounded events or barriers at a point relevant to the implementation. For a read-then-write algorithm, coordinating only request launch leaves the interleaving unproven. Never wait at a two-party barrier after one actor has acquired a lock needed by the other.
- For lock-based designs, hold the relevant lock with one connection, start the competing operation, establish contention through an observable synchronization point, then release the lock. Bound waits, release gates in cleanup, and join or cancel every actor even if an assertion fails.
- Collect both outcomes without assuming which actor wins. For this contract assert one success, one specific conflict, one reservation row for the winning actor, and zero remaining seats in a fresh transaction. A timeout or unrelated server error must fail the test.
- Separately exercise replay when idempotency is supported. Submit the same key and payload after a committed success and verify the documented response and a single durable effect. Test concurrent duplicates and key reuse with different payloads according to the contract. Other tenants' keys should follow the documented scope.

Use the application's isolation level and retry policy. If concurrency cannot be controlled, describe the test as a concurrent request check and report the unverified interleaving. [PostgreSQL transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html)
