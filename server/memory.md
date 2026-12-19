# Kairos backend development preferences

During final diff review, check every new or changed FastAPI handler for a concise docstring that explains its caller-visible contract. Include ownership, ordering, write effects, or error behavior when they matter.

Document what public request and response models represent. Give validators and helpers a docstring when they enforce a non-obvious rule, such as counting UTF-16 units before trimming. Keep docstrings current when behavior changes and check the generated OpenAPI descriptions after editing route or schema documentation.
