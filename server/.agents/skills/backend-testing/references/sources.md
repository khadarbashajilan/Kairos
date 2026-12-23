# Research behind the workflow

## Official references

- Fixture scope, safe acquisition, and teardown after partial setup. [pytest fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)
- Sharing a test across inputs with the same behavioral expectation. [pytest parametrization](https://docs.pytest.org/en/stable/how-to/parametrize.html)
- Async client selection, lifespan, and substituting FastAPI dependencies. [FastAPI async tests](https://fastapi.tiangolo.com/advanced/async-tests/) and [dependency overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/)
- Session ownership, savepoints, and visibility across competing transactions. Match the documentation to the installed versions. [SQLAlchemy transactions](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html), [SQLAlchemy asyncio](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html), and [PostgreSQL isolation](https://www.postgresql.org/docs/current/transaction-iso.html)

## Open-source skill precedents

- Adopted focused fixture reuse, parametrization, and boundary mocking from [Python Testing Patterns](https://github.com/wshobson/agents/blob/main/plugins/python-development/skills/python-testing-patterns/SKILL.md).
- Adopted verifying that a regression test fails for the intended reason from [Superpowers test-driven development](https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md).
- Adapted the inspect-before-acting workflow and conditional examples to backend testing from [Anthropic webapp-testing](https://github.com/anthropics/skills/blob/main/skills/webapp-testing/SKILL.md).
