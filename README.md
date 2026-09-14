# VirtualSP: Stateful Consequence Modeling
![Run Tests](https://github.com/ataha24/VirtualSP/actions/workflows/test.yml/badge.svg)

> When Patients Remember: Enforcing Interpersonal Consequences in LLM-Based Clinical Simulations

A neurology-focused standardized patient simulation with **explicit state control** for realistic clinical training.

## Key Innovation

**This is not prompt engineering.** This is explicit patient state control.

The system separates:
- What the patient **knows** (clinical ground truth)
- What the patient is **willing to disclose** (gated by trust)
- How that changes based on **clinician behavior** (deterministic state machine)

**Prerequisites**: Python 3.9+.

```bash
# Quick Start (Mac/Linux)
./run.sh
```

> **Note**: This script sets up a virtual environment and installs dependencies automatically.
>
> For Windows, troubleshooting, or manual setup, see the **[Detailed Setup Guide](docs/setup.md)**.

## System Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Trainee UI    │────▶│ Utterance        │────▶│ State Machine   │
│   (Web Chat)    │     │ Classifier       │     │ (Deterministic) │
└─────────────────┘     └──────────────────┘     └────────┬────────┘
                                                          │
                        ┌──────────────────┐              │
                        │ Response         │◀─────────────┘
                        │ Generator        │
                        └────────┬─────────┘
                                 │
                        ┌────────▼─────────┐
                        │ Patient State    │
                        │ - Trust          │
                        │ - Disclosure     │
                        │ - Frustration    │
                        └──────────────────┘
```

## State Machine

Patient behavior is controlled by explicit state, not LLM whims:

| Trust Level | Behavior |
|------------|----------|
| > 0.7 | Full disclosure, clear timelines |
| 0.4 - 0.7 | Partial answers, vague timing |
| 0.2 - 0.4 | Minimal responses, one-word answers |
| < 0.2 | Refusal, topic changes, may leave |

Each trainee utterance is classified along 5 dimensions (question type, empathy, appropriateness, jargon use, topic sensitivity) and produces deterministic trust/frustration deltas. The LLM determines *how* to say things; the state machine determines *what* can be said.

## Cases Included

**Stroke & Vascular**
1. **Left MCA Stroke** - Classic presentation with arm weakness and aphasia
2. **Brainstem Stroke** (Wallenberg) - Crossed sensory findings
3. **TIA Vertebrobasilar** - Posterior circulation transient ischemia
4. **Stroke Mimic** (Hemiplegic migraine) - Key differentiating features

**Autoimmune & Inflammatory**
5. **Multiple Sclerosis** - Relapsing-remitting presentation
6. **Myasthenia Gravis** - Fatigable weakness, ocular involvement
7. **Guillain-Barré Syndrome** - Ascending weakness with areflexia
8. **Bacterial Meningitis** - Fever, neck stiffness, photophobia

**Cranial Nerve & Peripheral**
9. **Bell's Palsy** - Unilateral lower motor neuron facial weakness
10. **Tabes Dorsalis** - Posterior column degeneration

**Other**
11. **New Onset Seizure** - First unprovoked seizure workup
12. **Friedreich's Ataxia** - Progressive cerebellar and proprioceptive loss

Create additional cases in **Case Lab** from a chief complaint alone or from uploaded course material. Review a preview, then start that exact case. See the [implementation plan and usage guide](docs/case-generation.md).

## LLM Providers

The system defaults to local Ollama and supports per-session overrides. In **Settings**, choose a provider, enter a model ID and your OpenAI/Anthropic key, and save. API keys stay in memory and are not saved with browser preferences. A running model is required for custom case generation.

Supported backends:

| Provider | Setting | Notes |
|----------|---------|-------|
| OpenAI | `openai` | User API key and model ID; Responses API |
| Anthropic | `anthropic` | User API key and Claude model ID |
| Ollama | `ollama` | Local models (Llama 3.2, etc.) |
| Hugging Face | `huggingface` | Hosted inference API |
| llama.cpp | `llama_cpp` | OpenAI-compatible local server |
| Heuristic | `none` | Existing cases only; cannot synthesize cases |

## Project Structure

```
VirtualSP/
├── src/
│   ├── models/         # PatientState, Case definitions
│   ├── engine/         # DialogueEngine, ResponseGenerator
│   ├── classifiers/    # UtteranceClassifier
│   ├── rag/            # KnowledgeRetriever, CaseBuilder
│   ├── evaluation/     # Metrics, Baselines
│   └── api/            # FastAPI endpoints
├── web/                # Trainee interface (HTML/CSS/JS)
├── data/
│   ├── cases/          # JSON case files (12 predefined)
│   ├── knowledge/      # RAG corpus and vector index
│   └── rag_db/         # TF-IDF fallback store
├── tests/              # Unit and integration tests
└── docs/               # API and architecture docs
```

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_state.py -v

# Filter by keyword
pytest tests/ -k "disclosure"
```

Test coverage includes state dynamics, RAG retrieval, dynamic case generation, engine guardrails, API integration, and transcript export.

## RAG Knowledge Index

Build the knowledge index from PDFs in `data/knowledge/raw`:

```bash
python scripts/build_knowledge_index.py
```

Runtime toggles:
- `RAG_ENABLED=true|false`
- `RAG_TOP_K=4`
- `RAG_MIN_SCORE=0.15`
- `RAG_DEBUG_SOURCES=true|false`

Demo (dynamic cases, not limited to static JSON):

```bash
./scripts/demo_rag_mvp.sh
```

The RAG layer also supports user-uploaded corpora via the API (TTL-based, configurable size limits).

## Local Open-Source LLM (llama.cpp)

Run without OpenAI/Anthropic by using a local OpenAI-compatible llama.cpp server:

```bash
llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 8080
```

Then set:

```bash
DEFAULT_LLM_PROVIDER=llama_cpp
LLAMA_CPP_BASE_URL=http://127.0.0.1:8080/v1
LLAMA_CPP_MODEL=tinyllama
LLAMA_CPP_API_KEY=local
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/cases` | GET | List available cases |
| `/api/cases/rag/preview` | POST | Build dynamic case packet from RAG query |
| `/api/cases/rag/upload_corpus` | POST | Upload user corpus files for RAG |
| `/api/session/start` | POST | Start new encounter from predefined case |
| `/api/session/start_rag` | POST | Start encounter from dynamic RAG case |
| `/api/session/turn` | POST | Process trainee utterance |
| `/api/session/{id}/state` | GET | Get current state (debug) |
| `/api/session/{id}/transcript` | GET | Export transcript |
| `/api/session/{id}/studies` | GET | Get discovered lab/imaging results |
| `/api/session/{id}` | DELETE | End session |
| `/api/transcribe` | POST | Audio transcription (Whisper) |
| `/api/admin/rag/status` | GET | RAG health check |

Interactive API docs available at `http://localhost:8000/docs` when running.

## Configuration

Copy `.env.example` to `.env` and fill in your values:

```bash
# Optional server API keys (users can enter OpenAI/Anthropic keys in Settings)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
HF_API_KEY=hf_...

# Provider selection
DEFAULT_LLM_PROVIDER=ollama          # ollama | openai | anthropic | huggingface | llama_cpp
OPENAI_MODEL=gpt-4o-mini
# ANTHROPIC_MODEL=<model available to your account>

# Ollama (local)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2

# RAG
RAG_ENABLED=true
RAG_TOP_K=4
RAG_MIN_SCORE=0.15
RAG_DEBUG_SOURCES=false

# RAG corpus upload limits
RAG_CORPUS_TTL_SECONDS=3600
RAG_CORPUS_MAX_FILES=12
RAG_CORPUS_MAX_FILE_BYTES=8388608    # 8 MB per file

# Server
HOST=127.0.0.1
PORT=8000
DEBUG=true
```

## Evaluation

Compare against baselines:
- **Static LLM SP**: No state tracking
- **Prompt-Engineered SP**: Behavior in prompt, no explicit state

Metrics tracked:
- Diagnostic accuracy / time-to-localization
- Information yield per question
- Trust trajectory over conversation
- Variance between novice/expert trainees
