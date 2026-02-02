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



**Prerequisites**: Python 3.9+, OpenAI API Key.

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

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/cases` | GET | List available cases |
| `/api/session/start` | POST | Start new encounter |
| `/api/session/turn` | POST | Process trainee utterance |
| `/api/session/{id}/state` | GET | Get current state (debug) |
| `/api/session/{id}/transcript` | GET | Export transcript |
