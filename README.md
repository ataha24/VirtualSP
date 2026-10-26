# VirtualSP: Stateful Consequence Modeling
![Run Tests](https://github.com/ataha24/VirtualSP/actions/workflows/test.yml/badge.svg)

> When Patients Remember: Enforcing Interpersonal Consequences in LLM-Based Clinical Simulations

A neurology standardized patient simulator for practicing history taking. The patient remembers how
you treat them: build trust and they tell you more; rush or dismiss them and they hold back.

**Try it: https://virtualsp.fly.dev** (bring a free model key; see [Getting a key](#getting-a-model-key)).

## Key Idea

The language model does not decide what the patient reveals. An explicit state machine does.

- What the patient **knows**: the clinical ground truth in the case file
- What the patient is **willing to disclose**: gated by trust and by whether you asked
- How that changes with **clinician behavior**: deterministic trust and frustration updates

The state machine decides *what* can be said; the model only decides *how* to say it.

## Using the Site

1. Open **Settings → Model provider**, pick a provider, and paste your key. It stays in your
   browser tab and is never stored on the server.
2. Choose a patient from the clinic list and read their chart.
3. Take the history by typing, or click the microphone to dictate. End the encounter to see what you
   uncovered, what you missed, and how the patient's trust changed.

Dictation uses the browser's built-in speech recognition (Chrome, Edge, Safari). The mic button is
hidden in browsers that don't support it.

## How a Turn Works

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Trainee UI    │────▶│ Utterance        │────▶│ State Machine   │
│   (transcript)  │     │ Classifier       │     │ (deterministic) │
└─────────────────┘     └──────────────────┘     └────────┬────────┘
                                                          │
                        ┌──────────────────┐              │
                        │ Response         │◀─────────────┘
                        │ Generator        │
                        └────────┬─────────┘
                                 │
                        ┌────────▼─────────┐
                        │ Leak guardrail   │
                        └──────────────────┘
```

1. **Classify.** The utterance is classified for question type, empathy, appropriateness, jargon,
   and topic sensitivity, and for which not-yet-disclosed symptoms it asks about, however it is
   worded ("any changes in your hearing?" reaches a symptom described as "sounds are really loud").
2. **Update state.** Those labels produce deterministic trust and frustration changes, which set the
   disclosure level and decide which symptoms are released this turn.
3. **Generate.** The patient model gets a character sheet built from the case (persona, setting,
   temperament, exam findings), conversational rules (answer what was asked, don't re-list
   symptoms, small talk gets small talk), what it has already said, what it may now share, and what
   it is still holding back. The whole conversation is sent as chat turns.
4. **Check.** A guardrail rejects replies that leak undisclosed symptoms or contradict the case
   timeline, regenerates once, and otherwise falls back to a safe line.

| Trust | Behavior |
|-------|----------|
| > 0.7 | Full disclosure, clear timelines |
| 0.4 - 0.7 | Answers what's asked, vague on specifics and timing |
| 0.2 - 0.4 | Minimal responses |
| < 0.2 | Refusal, topic changes, may leave |

## Cases

Twelve cases. In the app, trainees see only the presentation, not the diagnosis.

| Presentation | Diagnosis |
|--------------|-----------|
| Acute Weakness | Left MCA stroke |
| Acute Dizziness | Brainstem stroke (Wallenberg) |
| Episodic Symptoms | Vertebrobasilar TIA |
| Headache with Neurological Symptoms | Hemiplegic migraine (stroke mimic) |
| Episodic Neurologic Deficits | Multiple sclerosis |
| Progressive Weakness | Myasthenia gravis |
| Progressive Weakness | Guillain-Barré syndrome |
| Acute Headache | Bacterial meningitis |
| Facial Symptoms | Bell's palsy |
| Sensory Ataxia | Tabes dorsalis |
| Loss of Consciousness | New-onset seizure |
| Progressive Gait Disorder | Friedreich's ataxia |

Cases are JSON files in `data/cases/`. Running locally, the RAG Case Lab can also generate cases at
runtime from a knowledge corpus.

## Getting a Model Key

VirtualSP is **bring-your-own-key**. Each user's key is sent with their own requests only, so the
hosted site costs almost nothing to run and nobody spends anyone else's credits. Step-by-step
instructions are in the **[API key guide](docs/api-keys.md)**.

| Provider | Free tier | Default model |
|----------|-----------|---------------|
| Google Gemini | Yes, no card needed (recommended) | `gemini-flash-lite-latest` |
| Groq | Yes | `openai/gpt-oss-120b` |
| OpenRouter | Yes | `openrouter/free` |
| Cerebras | Yes | `gpt-oss-120b` |
| OpenAI | No | `gpt-4o-mini` |
| Anthropic | No | `claude-sonnet-5-5` |
| Ollama | Local only, no key | `llama3.2` |

Any model can be overridden in Settings. Gemini, Groq, OpenRouter, and Cerebras are reached through
their OpenAI-compatible endpoints; the server only accepts those known base URLs. With no model
available, a rule-based heuristic patient answers instead.

## Running Locally

**Prerequisites**: Python 3.11+.

```bash
./run.sh          # creates a venv, installs requirements-local.txt, serves http://localhost:8000
```

`requirements-local.txt` is the full stack, including RAG; `requirements.txt` is the lean runtime
set the deployment uses. For Windows, troubleshooting, or manual setup, see the
**[Setup Guide](docs/setup.md)**.

To run without any hosted provider, point the server at a local
[llama.cpp](https://github.com/ggerganov/llama.cpp) server:

```bash
llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 8080

# .env
DEFAULT_LLM_PROVIDER=llama_cpp
LLAMA_CPP_BASE_URL=http://127.0.0.1:8080/v1
LLAMA_CPP_MODEL=tinyllama
```

### Configuration

Copy `.env.example` to `.env`. The settings that matter most:

| Variable | Purpose |
|----------|---------|
| `SESSION_SECRET` | Signs session tokens. Required when deploying (`openssl rand -hex 32`). |
| `DEFAULT_LLM_PROVIDER` | Fallback provider when a request doesn't name one |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` | Optional server-side fallback keys. **Never set these on a public deployment.** |
| `RAG_ENABLED` | `true` locally, `false` on the deployment |
| `RAG_TOP_K`, `RAG_MIN_SCORE`, `RAG_DEBUG_SOURCES` | Retrieval tuning and debug output |

### RAG Knowledge Index

Build the index from PDFs in `data/knowledge/raw`, then try a dynamic case:

```bash
python scripts/build_knowledge_index.py
./scripts/demo_rag_mvp.sh
```

The RAG layer also accepts user-uploaded corpora through the API (TTL-based, with size limits).

## Deployment

The site runs on [Fly.io](https://fly.io) at **https://virtualsp.fly.dev**. Every push to `master`
runs the tests and, if they pass, deploys automatically (`.github/workflows/deploy.yml`). See
**[docs/deployment.md](docs/deployment.md)** for the setup, secrets, and how to deploy by hand.

Encounter state is not kept on the server. It travels in an HMAC-signed token held by the browser
(`src/api/session_token.py`), so a trainee cannot edit their own trust score and any machine can
serve any turn. RAG cases and corpus upload are local-only; everything else works the same in both
environments.

## Project Structure

```
VirtualSP/
├── src/
│   ├── models/         # PatientState, Case definitions
│   ├── engine/         # DialogueEngine, ResponseGenerator (patient prompt)
│   ├── classifiers/    # UtteranceClassifier
│   ├── rag/            # KnowledgeRetriever, CaseBuilder
│   ├── evaluation/     # Metrics, baselines
│   └── api/            # FastAPI endpoints, session tokens
├── web/                # Trainee interface (HTML/CSS/JS)
├── data/
│   ├── cases/          # JSON case files (12 predefined)
│   ├── knowledge/      # RAG corpus and vector index
│   └── rag_db/         # TF-IDF fallback store
├── scripts/            # Index building, RAG demo
├── tests/              # Unit and integration tests
├── docs/               # Setup, deployment, API key guide, API reference
├── app.py              # Production entrypoint (re-exports the FastAPI app)
├── Dockerfile          # Production image
└── fly.toml            # Fly.io config
```

## API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/cases` | GET | List available cases |
| `/api/session/start` | POST | Start an encounter from a predefined case |
| `/api/session/turn` | POST | Process a trainee utterance |
| `/api/session/state` | POST | Current state (debug and debrief) |
| `/api/session/transcript` | POST | Export the transcript |
| `/api/session/studies` | POST | Lab and imaging results discovered so far |
| `/api/cases/rag/preview` | POST | Build a dynamic case from a RAG query |
| `/api/cases/rag/upload_corpus` | POST | Upload corpus files for RAG |
| `/api/session/start_rag` | POST | Start an encounter from a dynamic case |
| `/api/transcribe` | POST | Server-side Whisper transcription (needs a server OpenAI key; the web UI dictates in the browser instead) |
| `/api/admin/rag/status` | GET | RAG health check |

Sessions are stateless: `/api/session/start` returns a signed `session` token, each call sends it
back, and `/api/session/turn` returns a refreshed one. If the model provider fails, the turn returns
502 without a new token, so the encounter is unchanged and the client can resend. Credentials travel
in the `X-LLM-Provider`, `X-LLM-Api-Key`, `X-LLM-Model`, and `X-LLM-Base-Url` headers.

Interactive API docs are at `http://localhost:8000/docs` when running locally.

## Testing

```bash
pytest tests/ -v                  # everything
pytest tests/test_state.py -v     # one file
pytest tests/ -k "disclosure"     # by keyword
```

Coverage includes state dynamics, disclosure gating, engine guardrails, RAG retrieval and dynamic
case generation, session tokens, API integration, and transcript export. CI runs the suite on every
push and pull request.

## Evaluation

Compared against two baselines:
- **Static LLM SP**: no state tracking
- **Prompt-engineered SP**: behavior described in the prompt, no explicit state

Metrics tracked:
- Diagnostic accuracy and time to localization
- Information yield per question
- Trust trajectory over the conversation
- Variance between novice and expert trainees
