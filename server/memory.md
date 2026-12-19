# Kairos backend development preferences

During final diff review, check every new or changed FastAPI handler for a concise docstring that explains its caller-visible contract. Include ownership, ordering, write effects, or error behavior when they matter.

Document what public request and response models represent. Give validators and helpers a docstring when they enforce a non-obvious rule, such as counting UTF-16 units before trimming. Keep docstrings current when behavior changes and check the generated OpenAPI descriptions after editing route or schema documentation.

When planning work on a backend feature, include a modularization step for that feature. Keep HTTP handling in its router, validation and API contracts in its schemas, and database operations and transaction boundaries in a feature-specific service file. Use the existing auth package as the local example. Verify the existing API behavior before and after extraction.

Include the feature's tests in modularization reviews. Group cases by behavior, keep shared fixtures scoped to the feature, and verify that pytest still collects and passes the existing cases after moving them.
