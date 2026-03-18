# Student Tutor v1 Architecture (Semantic Kernel)

**Status:** Phase 1 — Reference implementation (the OLD way)

**Purpose:** This implementation demonstrates a student tutoring app built entirely with Semantic Kernel. It is a **before** snapshot for a migration guide to Microsoft Agent Framework (Phase 2).

---

## Tech Stack

- **Python:** 3.12+
- **LLM Orchestration:** Semantic Kernel 1.27+
- **Specialist LLM:** OpenAI GPT-4o (all plugins + orchestrator)
- **Classifier LLM:** Anthropic Claude Haiku (fast, cheap routing)
- **Backend:** FastAPI 0.115+
- **Frontend:** Next.js 14 + Tailwind CSS
- **Deployment:** Docker Compose (backend + frontend)

---

## System Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Frontend (Next.js)                │
│  - Landing page with SK limitations (v1)            │
│  - Chat UI with plugin/classifier visibility        │
│  - Routes to /api/{session,health}                  │
└────────────────────────┬────────────────────────────┘
                         │
                    HTTP POST
                         │
           ┌─────────────▼────────────────┐
           │   Backend (FastAPI)          │
           │                              │
           │  /session/start              │
           │  /session/{id}/message       │
           │  /session/{id}               │
           │  /health                     │
           └─────────────┬────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
   ┌─────────┐    ┌────────────┐   ┌──────────┐
   │ Semantic│    │ Anthropic  │   │OpenAI    │
   │ Kernel  │    │(Haiku)     │   │(GPT-4o) │
   │         │    │Classifier  │   │Plugins   │
   │Orchestr │    │            │   │Services  │
   │-ator +  │    │OUTSIDE SK  │   │          │
   │Plugins  │    │(raw SDK)   │   │          │
   └─────────┘    └────────────┘   └──────────┘
```

---

## Component Breakdown

### 1. Kernel Setup (`kernel/setup.py`)

Factory function that:
- Creates a `Kernel` instance
- Registers OpenAI service (GPT-4o)
- Registers 5 plugins (math, history, english, guardrail, escalation)

**Key code:**
```python
def build_kernel() -> Kernel:
    kernel = Kernel()
    kernel.add_service(OpenAIChatCompletion(...))
    kernel.add_plugin(MathPlugin(), plugin_name="math")
    # ... other plugins
    return kernel
```

### 2. Plugins (`plugins/*.py`)

Each plugin is a class with `@kernel_function` decorated methods:

- **MathPlugin:** `solve_math()`, `explain_concept()`
- **HistoryPlugin:** `answer_question()`, `explain_event()`
- **EnglishPlugin:** `help_writing()`, `explain_grammar()`
- **GuardrailPlugin:** `check_content()` ← Uses OpenAI Moderation API
- **EscalationPlugin:** `alert_teacher()` ← Logs and returns escalation message

**Key limitation:** Guardrail is a **callable plugin**, not middleware. The orchestrator must explicitly invoke it.

### 3. Orchestrator (`agents/orchestrator.py`)

A `ChatCompletionAgent` that:
- Has instructions routing math → math plugin, history → history plugin, etc.
- Knows about all 5 plugins
- Uses `FunctionChoiceBehavior.Auto()` to auto-invoke functions
- **Must** explicitly call guardrail.check_content in its instructions

**Key code:**
```python
ORCHESTRATOR_INSTRUCTIONS = """
For math questions: call math.solve_math or math.explain_concept
...
ALWAYS call guardrail.check_content before returning any response
"""
```

### 4. Classifier (`agents/classifier.py`)

**Does NOT use Semantic Kernel.** Uses raw Anthropic SDK:

```python
class ClassifierService:
    def __init__(self):
        self.client = Anthropic(api_key=...)
    
    async def classify(self, question: str) -> dict:
        # Sends prompt to Haiku, gets back {"category": "MATH|HISTORY|ENGLISH|ESCALATION", ...}
```

**Why outside SK?** Semantic Kernel has no clean way to implement a lightweight routing agent. There's no concept of a "zero-tool" agent.

### 5. Session Router (`routers/session.py`)

FastAPI routes:
- `POST /session/start` — Initialize session, get welcome message
- `POST /session/{session_id}/message` — Send message, invoke orchestrator
- `GET /session/{session_id}` — Get transcript

**Flow for each message:**
1. Classify question (Haiku, outside SK)
2. Invoke orchestrator with question (SK, all plugins available)
3. Orchestrator calls guardrail → specialist plugin
4. Return response with metadata (plugin invoked, classifier category, etc.)

### 6. Frontend

- **Landing page** (`app/page.tsx`) — Lists SK limitations and Phase 2 improvements
- **Chat page** (`app/student/page.tsx`) — Shows plugin invocations and classifier categories

UI highlights SK-specific details that disappear in Phase 2:
- Shows which @kernel_function was called
- Shows classifier category separately
- Info panel explains SK routing flow

---

## Data Models

### AgentResponse
```python
class AgentResponse(BaseModel):
    session_id: str
    response: str
    plugin_invoked: Optional[str]         # e.g., "math.solve_math"
    cache_hit: bool                       # SK cache_seed match
    guardrail_triggered: bool             # check_content returned "blocked:"
    routing_method: str = "sk-function-calling"
    classifier_category: Optional[str]    # MATH, HISTORY, ENGLISH, ESCALATION
    escalation_reason: Optional[str]
```

### SessionState
```python
class SessionState(BaseModel):
    session_id: str
    messages: list[Message]
    current_plugin: Optional[str]
    created_at: datetime
    updated_at: datetime
```

---

## Prompt Caching (SK Limitation #1)

### What SK offers: `cache_seed`

Identical prompts with the same `cache_seed` hit cache:
```python
settings = OpenAIChatPromptExecutionSettings(
    service_id="openai",
    cache_seed=hashlib.sha256(prompt_text.encode()).hexdigest()[:32],
)
```

**Problem:** "What is 2+2?" and "What is 2 plus 2?" are different strings → different hash → **MISS**.

### Phase 2: SemanticCacheMiddleware

Uses vector embeddings with cosine similarity ≥ 0.92. Both questions map to same semantic space → **HIT**.

---

## Four Key Limitations (Setup for Phase 2 Narrative)

### 1. No Integrated Triage/Router

**The Problem:**
- Classifier lives **outside** the kernel (raw Anthropic SDK)
- SK has no concept of a "zero-tool" routing agent
- The classifier and orchestrator are decoupled — bad DX

**Code Evidence:**
```python
# In routers/session.py
classification = await _classifier.classify(question)  # Separate call
response = await orchestrator.invoke(input=question)    # Orchestrator has no idea about classification
```

**Phase 2 Fix:** Triage agent is a first-class SK agent with zero tools. Clean integration.

---

### 2. Orchestrator Accumulates All Plugins

**The Problem:**
- The orchestrator knows about math, history, english, guardrail, escalation
- No separation of concerns
- Hard to add new specialists — must update orchestrator instructions

**Code Evidence:**
```python
ORCHESTRATOR_INSTRUCTIONS = """
For math: call math.solve_math
For history: call history.answer_question
For English: call english.help_writing
For inappropriate: FIRST call guardrail, THEN escalation
..."""

# Every plugin in the filter
FunctionChoiceBehavior.Auto(
    filters={"included_plugins": ["math", "history", "english", "guardrail", "escalation"]}
)
```

**Phase 2 Fix:** Each specialist is a standalone agent. Triage has zero tools. Handoff-based delegation.

---

### 3. Prompt-Level Caching Only

**The Problem:**
- `cache_seed` matches exact prompt text
- Semantic variations (paraphrases) miss cache
- Not useful for student tutoring (questions vary)

**Code Evidence:**
```python
# Same string → same seed → CACHE HIT
seed1 = sha256("What is 2+2?").hexdigest() == seed2

# Different string → different seed → CACHE MISS
seed3 = sha256("What is 2 plus 2?").hexdigest() != seed2
```

**Phase 2 Fix:** SemanticCacheMiddleware uses embeddings. Vector similarity ≥ 0.92 → HIT.

---

### 4. Guardrail Is Callable, Not Always-On

**The Problem:**
- Guardrail is a plugin the orchestrator must explicitly invoke
- If orchestrator forgets, content goes unchecked
- Not defensive enough for student safety

**Code Evidence:**
```python
# Orchestrator instructions (human-written)
ORCHESTRATOR_INSTRUCTIONS = """
ALWAYS call guardrail.check_content before returning any response
"""

# But if someone edits instructions and forgets, guardrail never runs.
```

**Phase 2 Fix:** AgentMiddleware runs on EVERY response automatically. No opt-in.

---

## Testing

Run tests with:
```bash
cd backend
python -m pytest tests/ -v
```

No tests are included in Phase 1 (intentional). Phase 2 includes test examples for Agent Framework.

---

## Deployment

### Local Development

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -e .
export OPENAI_API_KEY=sk-...
export ANTHROPIC_API_KEY=sk-ant-...
python main.py

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

### Docker

```bash
docker-compose up
# Backend: http://localhost:8000
# Frontend: http://localhost:3000
```

---

## Migration Path (Phase 1 → Phase 2)

| Aspect | Phase 1 (SK) | Phase 2 (MAF) |
|--------|---|---|
| **Triage** | Separate Haiku classifier (outside kernel) | Triage agent (first-class) |
| **Specialists** | Plugins in orchestrator | Standalone agents |
| **Routing** | Orchestrator + manual classifier call | Triage → handoff to specialists |
| **Caching** | Prompt-level `cache_seed` | Semantic middleware (embeddings) |
| **Guardrail** | Callable plugin (explicit invoke) | Middleware (always-on) |
| **Separation of Concerns** | ❌ Orchestrator accumulates all | ✅ Each agent has one job |
| **Scalability** | Hard to add specialists | Easy — add agent + handoff |

---

## References

- **Semantic Kernel Docs:** https://learn.microsoft.com/en-us/semantic-kernel/
- **Agent Framework Docs:** https://learn.microsoft.com/en-us/agent-framework/
- **Migration Guide:** https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-semantic-kernel

---

## See Also

- `RESEARCH.md` — Deep technical dive on Agent Framework
- Phase 2 (`../v2-agent-framework/`) — Same app, migrated to MAF
