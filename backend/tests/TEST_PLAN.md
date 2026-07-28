# DataAgent Enterprise Test Plan

## 1. Architecture Assessment

DataAgent is organized as a modular enterprise Agent platform:

- FastAPI API layer: health and trace endpoints.
- Agent layer: AnalystAgent, SQLAgent, ReportAgent, DataAnalystAgent.
- Runtime layer: LangGraph-style AgentRuntime, state, nodes, roles, checkpoints, resume/retry loop.
- Workflow layer: DataAnalysisWorkflow and abstract WorkflowEngine.
- Model Gateway: provider abstraction, model routing, retry, timeout, fallback, token/cost accounting.
- Tool System: SQLTool, PythonAnalysisTool, ChartTool, ToolRegistry.
- Data layer: PostgreSQL connection manager, DuckDB OLAP engine, Redis cache interface, schema parser, sampler, SQL executor.
- Semantic Layer: YAML + repository-backed metric definitions, business rules, field mappings, term resolution.
- Evaluation: trace-based metrics for task success, SQL accuracy, tool calling accuracy, answer quality.
- Observability: AgentTraceRecorder, in-memory trace store, `GET /api/v1/trace/{task_id}`.
- Domain plugins: enterprise plugin active; finance/game/entertainment/medical placeholders.

## 2. System Areas Under Test

| Area | Risk Focus | Current Test Coverage | Required Next Coverage |
|---|---|---:|---|
| Agent Runtime | loop correctness, checkpoint, retry/resume | yes | persistence-backed checkpoint tests |
| Workflow | structured result, workflow invocation | yes | cancellation/failure workflows |
| Model Gateway | routing, retry, fallback, accounting | yes | provider contract tests with HTTP fakes |
| Tool System | SQL safety, Python analysis, chart output | partial | tool permission and malformed input tests |
| Database | schema parsing, SQL execution, sampling | partial | PostgreSQL/DuckDB integration in CI services |
| Redis | cache key/TTL behavior | partial | real Redis integration and concurrency tests |
| Semantic Layer | metric/rule/term resolution | yes | versioning and invalid YAML tests |
| Evaluation | metric scoring from trace | yes | batch eval reports and regression thresholds |
| Observability | trace recording/API retrieval | yes | retention, masking, trace persistence |

## 3. Test Directory Strategy

The new directories classify future tests without moving existing files:

```text
tests/
  unit/
  integration/
  agent/
  workflow/
  performance/
  security/
  regression/
```

Existing flat tests remain valid for the current discovery command.

## 4. Test Case Inventory

### Smoke Test

| ID | Case | Acceptance |
|---|---|---|
| SMK-001 | FastAPI app starts and health endpoint returns service identity | HTTP 200; version present |
| SMK-002 | Trace endpoint returns 404 for unknown task | HTTP 404; no server error |
| SMK-003 | Enterprise plugin loads | active plugin available in registry |
| SMK-004 | Semantic YAML loads | no parser errors; required metrics exist |

### Unit Test

| ID | Case | Acceptance |
|---|---|---|
| UNT-001 | ModelRouter selects expected model by task type | exact model route match |
| UNT-002 | ModelGateway retries transient provider failures | success after configured retry |
| UNT-003 | SQL read-only guard rejects mutating SQL | `ValueError` raised |
| UNT-004 | Semantic term resolves to metric and source field | expected table/column returned |
| UNT-005 | RedisCache builds namespace keys and TTL | key and expiration match |
| UNT-006 | Evaluation metrics compute expected scores | scores in [0, 1] and expected values |
| UNT-007 | TraceRecorder records model/tool calls | token, latency, params, result persisted |

### Integration Test

| ID | Case | Acceptance |
|---|---|---|
| INT-001 | SQLite real data analysis path | SQL executes against real temporary DB |
| INT-002 | PostgreSQL schema introspection against CI DB | real schema returned, no mock data |
| INT-003 | DuckDB OLAP SELECT execution | DataFrame returned for real OLAP source |
| INT-004 | Redis cache against CI Redis service | set/get/delete and TTL pass |
| INT-005 | FastAPI trace API returns stored trace | HTTP 200 and trace fields match |

### Agent Test

| ID | Case | Acceptance |
|---|---|---|
| AGT-001 | AnalystAgent produces structured report | plan/sql/analysis/chart/report/trace present |
| AGT-002 | SQLAgent requires Semantic Layer | generation without semantic layer fails |
| AGT-003 | SQLAgent uses semantic metric context | SQL targets expected table/column |
| AGT-004 | ReportAgent summarizes trend and anomalies | title/summary/sections non-empty |
| AGT-005 | Agent trace captures tool calls | SQL/Python/Chart/Report calls present |

### Workflow Test

| ID | Case | Acceptance |
|---|---|---|
| WFL-001 | Enterprise workflow completes | status `completed` |
| WFL-002 | Runtime saves checkpoints per phase | checkpoints include plan/execute/reflect/completed |
| WFL-003 | Runtime resumes from checkpoint | resumes from latest state |
| WFL-004 | Runtime retries transient node failure | succeeds within retry budget |
| WFL-005 | Workflow failure preserves trace | failure trace and error metadata present |

### Performance Test

| ID | Case | Acceptance |
|---|---|---|
| PRF-001 | Health endpoint latency | p95 < 100 ms locally |
| PRF-002 | Trace API latency | p95 < 150 ms for in-memory store |
| PRF-003 | SQLite enterprise analysis latency | p95 < 1 s for 10k rows |
| PRF-004 | Semantic resolution latency | p95 < 50 ms for 1k metrics |
| PRF-005 | Evaluation batch throughput | >= 100 cases/s in local deterministic mode |

### Stress Test

| ID | Case | Acceptance |
|---|---|---|
| STR-001 | 100 concurrent trace writes | no lost task IDs |
| STR-002 | 100 concurrent trace reads | no HTTP 500 |
| STR-003 | Repeated Agent workflow runs | no memory leak trend across 1k runs |
| STR-004 | Redis hot query cache churn | no key collision across namespaces |
| STR-005 | Model gateway fallback storm | graceful failure; no unhandled exception |

### Security Test

| ID | Case | Acceptance |
|---|---|---|
| SEC-001 | SQL injection and multi-statement rejection | mutating/multi-statement SQL rejected |
| SEC-002 | Semantic guard required before SQL | SQLAgent fails closed |
| SEC-003 | Trace sensitive field masking | secrets/API keys not exposed in trace payload |
| SEC-004 | Redis namespace isolation | tenant/task keys do not collide |
| SEC-005 | API error responses do not leak stack traces | sanitized error payload |
| SEC-006 | Tool parameters validation | invalid parameters rejected before execution |

### Regression Test

| ID | Case | Acceptance |
|---|---|---|
| REG-001 | Enterprise sales decline eval case | overall score >= 0.90 |
| REG-002 | Model routing baseline | selected routes unchanged unless approved |
| REG-003 | Semantic metric baseline | core metric mappings unchanged |
| REG-004 | Trace schema baseline | API response remains backward compatible |
| REG-005 | Domain plugin baseline | enterprise active; future domains placeholder |

## 5. Test Metrics

| Metric | Target |
|---|---:|
| Unit pass rate | 100% |
| Smoke pass rate | 100% |
| Critical integration pass rate | 100% |
| Regression pass rate | >= 99% |
| Agent task success rate | >= 95% |
| SQL accuracy | >= 95% |
| Tool calling accuracy | >= 98% |
| Answer quality | >= 90% |
| Trace coverage for Agent runs | 100% |
| Security critical findings | 0 open |
| p95 enterprise analysis latency | < 3 s for standard dataset |
| p95 trace lookup latency | < 300 ms with persistent store |

## 6. Acceptance Criteria

Production readiness requires:

1. All smoke, unit, security-critical, and regression tests pass.
2. No business SQL executes unless Semantic Layer context is present.
3. No mutating SQL is accepted by SQL tools.
4. Every Agent task has a retrievable trace by task ID.
5. Evaluation baseline for enterprise sales decline meets configured thresholds.
6. PostgreSQL, DuckDB, and Redis integration tests pass in CI service environment.
7. Observability payloads contain no secrets.
8. Test reports are reproducible in CI.

## 7. Automated Test Plan

### Local Developer Gate

```powershell
cd C:\03_Agent\Project\DataAgent\backend
python -m unittest discover -s tests
python -m compileall app tests
```

### CI Stage 1: Fast Feedback

- Smoke tests
- Unit tests
- Agent deterministic tests
- Semantic tests
- Evaluation metric tests

### CI Stage 2: Service Integration

Requires ephemeral services:

- PostgreSQL
- Redis
- DuckDB package available in environment

Run:

- Database integration tests
- Redis cache integration tests
- Trace API integration tests

### CI Stage 3: Agent Regression

- Load YAML evaluation cases from `app/evaluation/test_cases`
- Run deterministic Agent workflows
- Compute task success, SQL accuracy, tool calling accuracy, answer quality
- Fail build if thresholds are not met

### CI Stage 4: Performance and Stress

- Nightly, not every commit
- Use fixed synthetic test databases generated by CI fixtures, not production or embedded business mock data
- Collect p50/p95/p99 latency, error rate, memory growth

### CI Stage 5: Security

- SQL guard tests
- dependency vulnerability scan
- trace secret scanning
- API error leakage tests
- tool parameter fuzzing

## 8. Immediate Gaps

- Current trace store is in-memory; production needs persistent trace storage.
- PostgreSQL/Redis tests need CI service containers.
- DuckDB dependency is declared but may not be installed locally.
- Security tests should add secret masking checks before exposing traces broadly.
- Performance/stress tests should be marked separately to avoid slowing normal development.
