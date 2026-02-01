# VirtualSP: Stateful Consequence Modeling

> When Patients Remember: Enforcing Interpersonal Consequences in LLM-Based Clinical Simulations

A neurology-focused standardized patient simulation with **explicit state control** for realistic clinical training.

## Key Innovation

**This is not prompt engineering.** This is explicit patient state control.

The system separates:
- What the patient **knows** (clinical ground truth)
- What the patient is **willing to disclose** (gated by trust)
- How that changes based on **clinician behavior** (deterministic state machine)

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your API keys

# Run the server
python -m uvicorn src.api.main:app --reload

# Open http://localhost:8000
```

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
BMDS2026/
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

## Hypothesis

> Enforcing a persistent patient state—tracking trust, emotional reactivity, and information withholding—produces more realistic encounters, lower apparent diagnostic performance, and greater variance between novice and expert trainees compared to static LLM SP simulations.

This is falsifiable. That's why it's good.
