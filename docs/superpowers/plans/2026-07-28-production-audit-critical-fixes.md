# Production Audit Critical Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restore the real AIChat Universal Workflow path and close the highest-risk stream and file-import security defects identified by the production audit.

**Architecture:** Keep the existing Agent, Workflow, Retrieval, and frontend page architecture unchanged. Normalize authentication and result serialization at API boundaries, convert stream failures into explicit SSE events, and enforce configurable filesystem roots at import boundaries.

**Tech Stack:** React 19, TypeScript 5.8, Fetch/SSE, FastAPI, Pydantic Settings, pytest, Node test runner.

## Global Constraints

- Preserve the current Agent core architecture.
- Do not touch user-modified runtime SQLite files.
- Use test-driven development for every behavior change.
- Do not expose API keys or secrets in logs, tests, or responses.
- Keep DataAsset and RAG imports compatible with `C:\03_Agent\Data\DataSources` and `C:\03_Agent\Data\RAG` through explicit configuration.

---

### Task 1: Universal SSE Authentication

**Files:**
- Modify: `frontend/api/universalAnalysisApi.ts`
- Test: `frontend/api/universalAnalysisApi.test.ts`

**Interfaces:**
- Consumes: `authStorage.readTokens(): AuthTokens | null`
- Produces: `runStream()` requests with the same bearer token as all other authenticated APIs.

- [ ] Write a failing test proving `runStream()` reads `dataagent.access_token`.
- [ ] Run `npx tsx --test frontend/api/universalAnalysisApi.test.ts` and confirm the Authorization assertion fails.
- [ ] Replace direct `localStorage.getItem("accessToken")` access with `authStorage.readTokens()`.
- [ ] Re-run the test and TypeScript validation.

### Task 2: Universal SSE Result and Error Normalization

**Files:**
- Modify: `backend/app/api/v1/universal_analysis.py`
- Test: `backend/tests/test_universal_analysis_api.py`

**Interfaces:**
- Consumes: `dict[str, Any] | UniversalAnalysisResult`
- Produces: one stable final SSE payload with question, domain, data, analysis results, chart, report, trace, citations, and retrieval summary.

- [ ] Write a failing structured-datasource SSE test reproducing the dataclass `.get()` failure.
- [ ] Write a failing online-search error test requiring an `error` SSE event instead of a broken stream.
- [ ] Extract a result serializer shared by `/run` and `/run/stream`.
- [ ] Catch expected HTTP and runtime failures inside the generator and emit structured error events.
- [ ] Run targeted backend tests.

### Task 3: Import Path Whitelist

**Files:**
- Modify: `backend/app/core/config.py`
- Modify: `backend/app/api/dependencies.py`
- Modify: `backend/app/api/v1/data_assets.py`
- Modify: `backend/app/api/v1/rag.py`
- Modify: `.env.example`
- Test: `backend/tests/test_data_assets_import_api.py`
- Test: `backend/tests/test_rag_import_api.py`

**Interfaces:**
- Consumes: comma-separated `DATAAGENT_FILE_IMPORT_ALLOWED_ROOTS`
- Produces: HTTP 403 for import paths outside configured roots.

- [ ] Write failing API tests for allowed and denied DataAsset/RAG roots.
- [ ] Build the whitelist from settings instead of an empty singleton.
- [ ] Inject and enforce it at both admin import endpoints before filesystem scanning.
- [ ] Add the external DataSources and RAG parent root example without embedding secrets.
- [ ] Run targeted backend tests.

### Task 4: Verification

**Files:**
- No production files added.

- [ ] Run the frontend stream test.
- [ ] Run `npm run lint`.
- [ ] Run `npm run build`.
- [ ] Run the complete backend pytest suite.
- [ ] Run the repository secret scan.
- [ ] Confirm the two user-modified SQLite files remain unmodified by this work.
