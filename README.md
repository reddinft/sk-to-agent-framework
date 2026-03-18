# Semantic Kernel → Microsoft Agent Framework Migration

A practical migration guide for developers moving from **Semantic Kernel** to **Microsoft Agent Framework**.

Built around a real use case: a Student/Teacher AI tutoring app with orchestrator routing, specialist agents, content guardrails, and prompt caching.

---

## The Story

Microsoft Agent Framework is the unified successor to Semantic Kernel + AutoGen. If you have a Semantic Kernel app today, this repo shows you exactly what changes and why.

```
v1-semantic-kernel/    ← Where you are today
v2-agent-framework/    ← Where you're going
MIGRATION.md           ← The diff, decision log, and guide
```

---

## The 4 Pain Points This Migration Fixes

| # | Semantic Kernel (v1) | Agent Framework (v2) |
|---|---|---|
| 1 | Classifier lives **outside** the kernel — no clean routing concept | **Triage agent** — zero tools, pure intent routing, first-class concept |
| 2 | Orchestrator registers **all plugins** — no separation of concerns | **HandoffBuilder** — specialists are standalone agents, triage knows nothing about their tools |
| 3 | `cache_seed` — exact prompt match only ("2+2" ≠ "two plus two") | **SemanticCacheMiddleware** — vector similarity (cosine ≥ 0.92), Qdrant-backed |
| 4 | Guardrail is a **callable plugin** — orchestrator must explicitly invoke it | **AgentMiddleware** — always-on, runs on every agent output automatically |

---

## Quick Start

### v1 — Semantic Kernel
```bash
cd v1-semantic-kernel
cp .env.example .env   # add OPENAI_API_KEY + ANTHROPIC_API_KEY
docker-compose up
# http://localhost:3000
```

### v2 — Agent Framework
```bash
cd v2-agent-framework
cp backend/.env.example backend/.env
docker-compose up
# http://localhost:3000
```

---

## What You'll See

**v1 UI** shows:
- Which `@kernel_function` was invoked (e.g. `math.solve_math`)
- Routing path: Classifier → Orchestrator → Plugin
- Prompt cache hit (exact match only)

**v2 UI** shows:
- Which agent is active (colour-coded badge)
- Handoff animations: `triage → math_agent`
- Semantic cache hit 💾 (similar questions, not just identical)
- Guardrail block ⚠️ (automatic, not relying on orchestrator instructions)

---

## Framework Status

- **Semantic Kernel Python SDK:** GA (v1.27+, April 2025)
- **Microsoft Agent Framework Python:** Public Preview (`pip install agent-framework --pre`), GA ~Q2 2026
- **Note:** MAF is the official successor. Migration guides at [learn.microsoft.com/agent-framework](https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-semantic-kernel/)

---

## Repo Structure

```
v1-semantic-kernel/
  backend/
    kernel/setup.py          # Kernel factory
    plugins/                 # @kernel_function decorated plugins
    agents/orchestrator.py   # SK ChatCompletionAgent (all plugins)
    agents/classifier.py     # Separate classifier — SK pain point #1
    services/cache.py        # cache_seed — SK pain point #3
  frontend/                  # Next.js 14
  ARCHITECTURE.md            # SK patterns + documented limitations

v2-agent-framework/
  backend/
    agents/triage.py         # Zero-tool triage agent
    agents/                  # Standalone specialist agents
    middleware/guardrail.py  # AgentMiddleware — always-on
    middleware/semantic_cache.py  # Vector similarity cache
    workflows/tutor_workflow.py   # HandoffBuilder topology
  frontend/                  # Next.js 14

MIGRATION.md                 # Coming: line-by-line migration guide
```

---

*Built by [Redditech](https://reddi.tech) as a reference implementation.*
