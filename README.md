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

## Cases Included

1. **Left MCA Stroke** - Classic presentation with arm weakness and aphasia
2. **Brainstem Stroke** (Wallenberg) - Crossed sensory findings
3. **Stroke Mimic** (Hemiplegic migraine) - Key differentiating features

## Evaluation

Compare against baselines:
- **Static LLM SP**: No state tracking
- **Prompt-Engineered SP**: Behavior in prompt, no explicit state

Metrics tracked:
- Diagnostic accuracy / time-to-localization
- Information yield per question
- Trust trajectory over conversation
- Variance between novice/expert trainees

## Project Structure

```
VirtualSP/
├── src/
│   ├── models/         # PatientState, Case definitions
│   ├── engine/         # DialogueEngine, ResponseGenerator
│   ├── classifiers/    # UtteranceClassifier
│   ├── rag/            # KnowledgeRetriever
│   ├── evaluation/     # Metrics, Baselines
│   └── api/            # FastAPI endpoints
├── web/                # Trainee interface
├── data/cases/         # JSON case files
└── tests/              # Unit tests
```

## Testing

```bash
# Run tests
pytest tests/ -v

# Run specific test file
pytest tests/test_state.py -v
```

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

MVP demo (dynamic cases, not limited to static JSON):

```bash
./scripts/demo_rag_mvp.sh
```

## Local Open-Source LLM (llama.cpp)

You can run without OpenAI/Anthropic by using a local OpenAI-compatible llama.cpp server.

Example:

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
| `/api/session/start` | POST | Start new encounter |
| `/api/session/start_rag` | POST | Start encounter from dynamic RAG case |
| `/api/session/turn` | POST | Process trainee utterance |
| `/api/session/{id}/state` | GET | Get current state (debug) |
| `/api/session/{id}/transcript` | GET | Export transcript |
