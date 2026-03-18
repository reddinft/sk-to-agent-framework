# Phase 1: Semantic Kernel Implementation

**What is this?** A complete, working student tutoring application built with **Semantic Kernel (the old way)**. It's a "before" snapshot for a two-phase migration demo.

**Why?** To teach developers the limitations of Semantic Kernel and how Microsoft Agent Framework improves on them.

---

## TL;DR

| What | Why | Location |
|------|-----|----------|
| **Full working app** | Proves SK can do the job | `/backend` + `/frontend` |
| **4 SK limitations** | Shows pain points | `ARCHITECTURE.md` section 3 |
| **Phase 2 roadmap** | Shows improvements | `ARCHITECTURE.md` section on "Migration Path" |
| **Docker setup** | Ready to run locally | `docker-compose.yml` |

---

## The Architecture at a Glance

```
Haiku Classifier (outside SK!)
            ↓
OpenAI Orchestrator (ChatCompletionAgent)
    ↓       ↓       ↓
[Math] [History] [English] [Guardrail] [Escalation]
    (all plugins in one agent)
            ↓
      Response
```

**Pain point:** Classifier outside kernel, orchestrator accumulates all plugins, guardrail is callable (not always-on).

---

## 4 Key Limitations

### 1. No Integrated Triage
- Classifier (Haiku) lives **outside** the Semantic Kernel using raw Anthropic SDK
- SK has no concept of a "zero-tool routing agent"
- **Phase 2 fix:** Triage agent is first-class, within the framework

### 2. Orchestrator Accumulates All Plugins
- Single `ChatCompletionAgent` knows about ALL plugins
- Hard to extend: adding a new specialist requires editing orchestrator instructions
- **Phase 2 fix:** Each specialist is a standalone agent; triage routes via handoff

### 3. Prompt-Level Caching Only
- `cache_seed` matches exact prompt text
- "What is 2+2?" ≠ "What is 2 plus 2?" → different cache entries
- **Phase 2 fix:** SemanticCacheMiddleware uses embeddings (cosine ≥ 0.92)

### 4. Guardrail Is Callable, Not Always-On
- Guardrail is a plugin that **must be explicitly invoked**
- If orchestrator forgets, content goes unchecked
- **Phase 2 fix:** AgentMiddleware runs on EVERY response automatically

---

## Key Files

| File | Purpose |
|------|---------|
| `ARCHITECTURE.md` | **Read this first.** Deep dive on limitations + comparison table |
| `README.md` | Quick start, API examples, what to look for |
| `backend/agents/orchestrator.py` | SK pattern: ChatCompletionAgent with all plugins |
| `backend/agents/classifier.py` | SK pain point: Classifier outside kernel (raw SDK) |
| `backend/plugins/*.py` | @kernel_function decorators (SK plugin pattern) |
| `backend/services/cache.py` | SK limitation: Prompt-level caching with cache_seed |
| `frontend/app/page.tsx` | Landing page explicitly lists SK limitations |
| `frontend/app/student/page.tsx` | Chat UI shows plugin metadata (visible SK plumbing) |

---

## How to Use This

### As a Learning Resource
1. Read `ARCHITECTURE.md` sections 1-3 (architecture + components)
2. Read the "Four Key Limitations" section (setup for Phase 2)
3. Look at code: `backend/agents/orchestrator.py` (monolithic), `backend/agents/classifier.py` (outside SK)
4. Run it locally and chat to see it in action
5. Open `../v2-agent-framework/` to see how Agent Framework fixes each issue

### For a Migration Path
- Use Phase 1 as your "baseline" implementation
- Compare Phase 2 side-by-side
- The ARCHITECTURE.md table "Migration Path (Phase 1 → Phase 2)" shows exact changes

### For Architecture Training
- Show this to team members learning LLM frameworks
- Explain the 4 limitations in the context of the code
- Have them predict Phase 2's solutions before looking at Phase 2

---

## Running Phase 1

### Prerequisites
- Python 3.12+
- Node 18+
- OpenAI API key
- Anthropic API key

### Quickstart
```bash
# Setup
cd v1-semantic-kernel
cp .env.example .env
# Edit .env with your API keys

# Option A: Docker (recommended)
docker-compose up
# Backend: http://localhost:8000
# Frontend: http://localhost:3000

# Option B: Local dev
# Terminal 1 — Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -e .
python main.py

# Terminal 2 — Frontend
cd frontend
npm install && npm run dev
```

### Test it
1. Visit http://localhost:3000
2. Click "Start Tutoring Session"
3. Ask: "What is 2+2?" → Orchestrator routes to math plugin
4. Look at response metadata: `plugin_invoked`, `classifier_category`, etc.

---

## Phase 2 Comparison

See `../v2-agent-framework/` for the **after** snapshot:

| Feature | Phase 1 (SK) | Phase 2 (MAF) |
|---------|---|---|
| Triage | Raw Anthropic SDK outside kernel | First-class Triage agent |
| Specialists | Plugins in orchestrator | Standalone agents |
| Routing | Orchestrator + manual classifier | Triage → handoff |
| Caching | Prompt-level `cache_seed` | Semantic middleware (embeddings) |
| Guardrail | Callable plugin (explicit invoke) | Middleware (always-on) |
| Code Complexity | Medium | Lower (cleaner separation) |
| Extensibility | Hard (edit orchestrator) | Easy (add agent + handoff) |

---

## Why This Exists

Microsoft released Agent Framework (MAF) in Oct 2025 (public preview). It's designed as a spiritual successor to Semantic Kernel, fixing the old pain points.

This repo shows:
1. **What Semantic Kernel can do** (Phase 1)
2. **What its limitations are** (4 documented, with code examples)
3. **How Agent Framework solves them** (Phase 2)

Perfect for:
- Teams migrating from SK to MAF
- Developers learning framework trade-offs
- Anyone building multi-agent systems

---

## Next Steps

1. ✅ **You are here:** Phase 1 (Semantic Kernel)
2. → Phase 2: Start building the Agent Framework version
   - Same app, different architecture
   - Triage agent (zero tools)
   - Specialist agents (standalone)
   - Semantic middleware
   - Guardrail middleware

---

## Questions?

- **ARCHITECTURE.md** — Deep technical dive
- **README.md** — API documentation and quick reference
- `backend/agents/orchestrator.py` — See SK pattern in action
- `backend/agents/classifier.py` — See SK limitation (outside kernel)

---

**Status:** Phase 1 complete ✅. Ready for Phase 2 comparison.
