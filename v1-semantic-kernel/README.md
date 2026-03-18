# Student Tutor v1 (Semantic Kernel)

**Phase 1 of a two-phase migration demo:** Building the same student tutoring app with Semantic Kernel (the old way) and then migrating to Microsoft Agent Framework (Phase 2).

This is a **reference implementation** showing SK limitations and why Agent Framework improves on them.

---

## Quick Start

### Prerequisites
- Python 3.12+
- Node 18+
- OpenAI API key
- Anthropic API key

### Setup

1. **Clone and enter directory**
   ```bash
   cd v1-semantic-kernel
   ```

2. **Create .env file**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. **Backend**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # or `venv\Scripts\activate` on Windows
   pip install -e .
   python main.py
   # Runs on http://localhost:8000
   ```

4. **Frontend (new terminal)**
   ```bash
   cd frontend
   npm install
   npm run dev
   # Runs on http://localhost:3000
   ```

5. **Visit http://localhost:3000**

---

## Architecture at a Glance

### The Old Way (Semantic Kernel)

```
Student Question
    ↓
Haiku Classifier (outside SK)
    ↓
Orchestrator Agent (SK) + All Plugins (math, history, english, guardrail, escalation)
    ↓
Response
```

**Pain points:**
1. ❌ Classifier lives outside kernel (raw SDK)
2. ❌ Orchestrator accumulates all plugins
3. ❌ Prompt-level caching only (exact text matches)
4. ❌ Guardrail is callable (must be explicitly invoked)

### The New Way (Agent Framework — Phase 2)

```
Student Question
    ↓
Triage Agent (zero tools, first-class)
    ↓
Handoff → [MathAgent | HistoryAgent | EnglishAgent | EscalationAgent]
    ↓
Response
```

**Improvements:**
1. ✅ Triage is a first-class agent
2. ✅ Each specialist is standalone
3. ✅ Semantic caching (similarity matching)
4. ✅ Guardrail middleware (always-on)

---

## File Structure

```
v1-semantic-kernel/
├── backend/
│   ├── kernel/
│   │   ├── __init__.py
│   │   └── setup.py              # Kernel factory
│   ├── plugins/
│   │   ├── __init__.py
│   │   ├── math_plugin.py        # @kernel_function decorators
│   │   ├── history_plugin.py
│   │   ├── english_plugin.py
│   │   ├── guardrail_plugin.py   # ← Must be explicitly called
│   │   └── escalation_plugin.py
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── orchestrator.py       # SK ChatCompletionAgent + all plugins
│   │   └── classifier.py         # Raw Anthropic SDK (outside SK!)
│   ├── services/
│   │   ├── __init__.py
│   │   └── cache.py              # Prompt-level caching (cache_seed)
│   ├── models/
│   │   ├── __init__.py
│   │   └── session.py            # AgentResponse, SessionState
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── session.py            # POST /session/start, message
│   │   └── health.py             # GET /health
│   ├── main.py                   # FastAPI app
│   ├── pyproject.toml
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── globals.css
│   │   ├── page.tsx              # Landing with SK limitations
│   │   └── student/
│   │       └── page.tsx          # Chat UI + plugin visibility
│   ├── package.json
│   ├── next.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   └── Dockerfile
├── docker-compose.yml
├── ARCHITECTURE.md               # Deep dive (4 SK limitations)
├── README.md                     # This file
└── .gitignore
```

---

## API Endpoints

### Health
```
GET /health/
```
Response:
```json
{
  "status": "ok",
  "kernel": "ready",
  "version": "0.1.0"
}
```

### Start Session
```
POST /session/start
Body: {"student_name": "Alice"}
```
Response:
```json
{
  "session_id": "uuid",
  "welcome": "Welcome, Alice! I'm here to help with math, history, and English."
}
```

### Send Message
```
POST /session/{session_id}/message
Body: {"message": "What is 2+2?"}
```
Response:
```json
{
  "session_id": "uuid",
  "response": "2+2 equals 4. This is basic arithmetic...",
  "plugin_invoked": "math.solve_math",
  "cache_hit": false,
  "guardrail_triggered": false,
  "routing_method": "sk-function-calling",
  "classifier_category": "MATH"
}
```

### Get Session
```
GET /session/{session_id}
```
Response:
```json
{
  "session_id": "uuid",
  "messages": [
    {"role": "assistant", "content": "..."},
    {"role": "user", "content": "..."}
  ],
  "created_at": "2026-03-18T...",
  "updated_at": "2026-03-18T..."
}
```

---

## Key Code Examples

### Plugin Definition (SK Pattern)
```python
from semantic_kernel.functions import kernel_function

class MathPlugin:
    @kernel_function(
        name="solve_math",
        description="Solve a math problem step by step"
    )
    async def solve_math(self, question: str) -> str:
        return f"Solution: ..."
```

### Orchestrator (All Plugins Known)
```python
ORCHESTRATOR_INSTRUCTIONS = """
For math: call math.solve_math
For history: call history.answer_question
For English: call english.help_writing
ALWAYS call guardrail.check_content first
"""

orchestrator = ChatCompletionAgent(
    kernel=kernel,
    instructions=ORCHESTRATOR_INSTRUCTIONS,
    arguments=KernelArguments(
        settings=OpenAIChatPromptExecutionSettings(
            function_choice_behavior=FunctionChoiceBehavior.Auto(
                filters={"included_plugins": ["math", "history", "english", "guardrail", "escalation"]}
            )
        )
    )
)
```

### Classifier (Outside SK, Raw SDK)
```python
# This is NOT idiomatic SK. But SK has no clean router concept.
class ClassifierService:
    def __init__(self):
        self.client = Anthropic(api_key=...)
    
    async def classify(self, question: str) -> dict:
        response = await self.client.messages.create(...)
        return json.loads(response.content[0].text)
```

---

## Testing

Phase 1 intentionally omits tests. Phase 2 includes test examples for Agent Framework patterns.

To add tests later:
```bash
cd backend
pip install pytest pytest-asyncio
pytest tests/ -v
```

---

## Docker

```bash
# Build and run both services
docker-compose up

# Backend: http://localhost:8000
# Frontend: http://localhost:3000
```

---

## What to Look For

This implementation is designed to teach by showing **limitations**:

1. **Classifier outside kernel** — See `agents/classifier.py`. Raw Anthropic SDK. SK has no clean router.
2. **Orchestrator with all plugins** — See `agents/orchestrator.py`. Everything in one agent.
3. **Prompt caching quirk** — See `services/cache.py`. Identical prompts only.
4. **Guardrail is callable** — See `plugins/guardrail_plugin.py` comment. If orchestrator forgets to invoke, content goes unchecked.

**Compare Phase 2** to see how Agent Framework fixes each.

---

## Phase 2 Comparison

See `../v2-agent-framework/` for the migrated version:
- Triage agent (first-class, zero tools)
- Specialist agents (standalone)
- Semantic middleware (vector similarity caching)
- Guardrail middleware (always-on)

Run the same tests on both versions to see the architectural differences.

---

## References

- **Semantic Kernel:** https://learn.microsoft.com/semantic-kernel/
- **Agent Framework:** https://learn.microsoft.com/agent-framework/
- **Migration Guide:** https://learn.microsoft.com/agent-framework/migration-guide/from-semantic-kernel
- **Architecture Deep Dive:** See `ARCHITECTURE.md`

---

## Notes for Developers

- This is Phase 1 of a **two-phase migration demo**
- **Do not treat Phase 1 as production-ready** — it's educational
- Phase 1 exists to show the **before** state
- Use Phase 2 (`../v2-agent-framework/`) as the recommended approach

---

## Questions?

This codebase is part of a structured migration guide. See `RESEARCH.md` for the original research and analysis.
