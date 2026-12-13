# Known Limitations & Unresolved Problems

In the spirit of transparent engineering (Section 5 & 7 of the assignment), below are the current limitations of this implementation and how they would be addressed in production:

1. **Keyword/Metadata Retrieval vs. Hybrid Vector Search**:
   - Currently, `search_knowledge()` uses token-weighted matching over titles, tags, and content with `active`/`outdated` status weighting. It works reliably for the seeded domain corpus, but would miss semantic synonyms at scale.
   - *Next step*: Add hybrid BM25 + dense embeddings (pgvector / Qdrant) with reranking.

2. **Simulated External Integrations**:
   - GitHub PR creation, Slack/Teams stakeholder notifications, Jira/Linear sync, and live telephony/WhatsApp APIs are modeled as local SQLite records (`patches`, `tickets`, `approvals`) and `sandbox_app/`.
   - *Next step*: Implement pluggable adapters with OAuth tokens, idempotency keys, and webhook listeners.

3. **Local Reasoning Mode Scope**:
   - Without an LLM API key in `.env`, arbitrary unseen prompts fall back to structured clarifying questions and knowledge lookup rather than free-form code generation. Providing `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY` enables live LLM reasoning on unseen inputs.

4. **Authentication vs. Demo Role Switcher**:
   - RBAC policies are enforced strictly on the backend (`X-User-Role` header + 403 audit logging), but the frontend allows switching roles via a dropdown for easy demonstration instead of enforcing OIDC/JWT login.
   - *Next step*: Replace the header with verified JWT session claims from SSO/Auth0.

5. **Single-Turn Async vs. Streaming SSE**:
   - The UI shows loading states while tool calls execute and displays full latency/trace results once complete. For long-running multi-step LLM investigations in production, streaming step-by-step tool events over Server-Sent Events (SSE) would improve perceived latency.

6. **Duplicate Detection & Automated Post-Merge Validation**:
   - Basic `duplicate` classification is represented in the schema, feedback flow, and RBAC model, but semantic deduplication across historical cases and automated post-deploy log monitoring (to auto-reopen tickets on regressions) are not yet wired to a background scheduler.
