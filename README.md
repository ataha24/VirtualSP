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

> **Note**: This script sets up a virtual environment and installs dependencies automatically
> from `requirements-local.txt` (full stack, including RAG). `requirements.txt` holds only the
> lean runtime set used by the deployment.
>
> For Windows, troubleshooting, or manual setup, see the **[Detailed Setup Guide](docs/setup.md)**.

You will also need a model API key — see the **[API key guide](docs/api-keys.md)** for free options.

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

Dynamic cases beyond this list can be generated at runtime via the RAG system.

## LLM Providers

VirtualSP is **bring-your-own-key**: each user supplies their own model API key in
**Settings → Model provider**. The key is held in the browser tab, sent per-request, and never
stored or logged server-side. Several providers have a free tier — see the
**[API key guide](docs/api-keys.md)**.

| Provider | Free tier | Notes |
|----------|-----------|-------|
| Google Gemini | ✅ | Recommended; no credit card required |
| Groq | ✅ | Fastest responses |
| OpenRouter | ✅ | Many models behind one key |
| Cerebras | ✅ | |
| OpenAI | ✗ | GPT-4o, GPT-4o-mini |
| Anthropic | ✗ | Claude |
| Ollama | ✅ | Runs locally; no key, local use only |
| llama.cpp | ✅ | OpenAI-compatible local server |
| Heuristic | — | Rule-based fallback when no key is set |

Everything except Anthropic and Ollama speaks the OpenAI wire format, so it is reached through the
`openai` provider with a different base URL.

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
├── docs/               # API and architecture docs
├── app.py              # Production entrypoint (re-exports the FastAPI app)
├── Dockerfile          # Production image
└── fly.toml            # Fly.io config
```

## Deployment

VirtualSP runs on [Fly.io](https://fly.io) at **https://virtualsp.fly.dev**. Every push to `master`
runs the tests and, if they pass, deploys automatically (`.github/workflows/deploy.yml`). The
hosted instance holds no model credentials — every user brings their own key — so it costs very
little to run. See [docs/deployment.md](docs/deployment.md).

Encounter state is not kept on the server. It travels in an HMAC-signed token held by the
browser (`src/api/session_token.py`), so a trainee cannot edit their own trust score, and any
machine can serve any turn. RAG dynamic cases and corpus upload are local-only; the 12 predefined
cases, the full state machine, and voice dictation (done in the browser) work identically in both
environments.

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
| `/api/session/state` | POST | Get current state (debug) |
| `/api/session/transcript` | POST | Export transcript |
| `/api/session/studies` | POST | Get discovered lab/imaging results |
| `/api/transcribe` | POST | Audio transcription (Whisper) |
| `/api/admin/rag/status` | GET | RAG health check |

Sessions are stateless. `/api/session/start` returns a signed `session` token that carries the
encounter state; each call sends it back and `/api/session/turn` returns a refreshed one. There is
no session to delete — the client simply drops the token. LLM credentials travel in
`X-LLM-Provider`, `X-LLM-Api-Key`, `X-LLM-Model`, and `X-LLM-Base-Url` headers.

Interactive API docs available at `http://localhost:8000/docs` when running.

## Configuration

Copy `.env.example` to `.env` and fill in your values:

```bash
# Signs the stateless session tokens. Required when deploying.
# Generate with: openssl rand -hex 32
SESSION_SECRET=...

# LLM API Keys — optional. Users normally supply their own key in the web UI.
# Setting one here makes the server fall back to it; never do this on a public deployment.
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
HF_API_KEY=hf_...

# Provider selection
DEFAULT_LLM_PROVIDER=ollama          # ollama | openai | anthropic | huggingface | llama_cpp
DEFAULT_MODEL=llama3.2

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
