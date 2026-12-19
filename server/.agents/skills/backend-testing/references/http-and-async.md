# HTTP and async tests

Choose a synchronous TestClient for ordinary request/response assertions. Use an async test when the test must also await database reads, async collaborators, or overlapping tasks. Follow the installed plugin's fixture and event-loop rules. For example, use pytest.mark.anyio with an asyncio backend for an asyncio-only driver, or the repository's pytest-asyncio configuration. Avoid enabling two plugins to claim the same test.

## Verify ownership and committed state together

This example assumes a project fixture provides an authenticated non-owner client and another creates a committed document. The example API hides foreign documents with 404. Use the actual project's contract. The table is the application's SQLAlchemy Core table object.

```python
import pytest
from sqlalchemy import select

@pytest.mark.anyio
async def test_non_owner_cannot_rename_document(
    non_owner_client, owned_document, async_engine, documents
):
    response = await non_owner_client.patch(
        f"/documents/{owned_document.id}", json={"title": "Replacement"}
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Document not found"}

    async with async_engine.connect() as connection:
        row = (await connection.execute(
            select(documents.c.title, documents.c.owner_id)
            .where(documents.c.id == owned_document.id)
        )).one()
    assert (row.title, row.owner_id) == (owned_document.title, owned_document.owner_id)
```

Back this case with a successful rename by the owner. An endpoint that returns 404 for everyone would otherwise pass the denial case. Use an immutable snapshot of the original fields so expected values cannot change with the operation.

## Start and close async resources on the owning loop

For a project using AnyIO, HTTPX, and asgi-lifespan, this fixture expects an application configured with disposable resources. Use the existing lifespan fixture when the project provides one. HTTPX's ASGI transport alone does not start application lifespan. [FastAPI async tests](https://fastapi.tiangolo.com/advanced/async-tests/)

```python
import pytest
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

@pytest.fixture
async def client(app, anyio_backend):
    async with LifespanManager(app) as manager:
        async with AsyncClient(
            transport=ASGITransport(app=manager.app),
            base_url="https://test.invalid",
        ) as client:
            yield client
```

Keep async fixture scope compatible with the event loop's lifetime. Await engine disposal, client closure, and worker shutdown before closing the loop. Give each concurrent task its own AsyncSession. For a cancellation-sensitive operation, wait for an observable checkpoint, cancel the task, await its termination, and verify the contract for persisted state and released resources. [SQLAlchemy async session guidance](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#using-asyncsession-with-concurrent-tasks)

## Substitute a provider without bypassing the operation

For FastAPI dependencies use the original dependency callable as the key, for example `monkeypatch.setitem(app.dependency_overrides, get_mailer, lambda: recording_mailer)`. The pytest fixture restores the previous mapping entry after the test. Use request-local apps or avoid overlapping tests that mutate the same mapping. Verify the destination and event identity with synthetic data. On a timeout, assert the contract for queued work or retryable state and confirm a retry does not duplicate a previously acknowledged effect when that guarantee applies. [FastAPI dependency overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/)

If testing the provider adapter itself, move the substitute one boundary outward to its HTTP transport. Return representative success, timeout, and malformed responses while keeping request construction and response parsing real.
