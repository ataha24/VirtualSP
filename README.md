<div align="center">

# VirtualSP

**Standardized patients that remember how you treat them.**

Build trust and the patient tells you more. Rush, lead, or dismiss them and they hold back.

[![Run Tests](https://github.com/ataha24/VirtualSP/actions/workflows/test.yml/badge.svg)](https://github.com/ataha24/VirtualSP/actions/workflows/test.yml)
[![Deploy](https://github.com/ataha24/VirtualSP/actions/workflows/deploy.yml/badge.svg)](https://github.com/ataha24/VirtualSP/actions/workflows/deploy.yml)

[**Open the clinic**](https://virtualsp.fly.dev) · [**How it works**](https://virtualsp.fly.dev/how-it-works) · [Get a free model key](docs/api-keys.md)

<img src="docs/images/encounter.jpg" alt="An encounter in VirtualSP: the patient's chart on the left, the interview transcript on the right" width="860">

</div>

---

> *When Patients Remember: Enforcing Interpersonal Consequences in LLM-Based Clinical Simulations*

A language model plays the patient, but **it does not decide what the patient reveals**. An explicit
state machine does. Every question you ask is classified, moves the patient's trust and frustration
by fixed rules, and only then decides which symptoms can come out. The model supplies the voice.

The first case library is twelve neurology presentations; the engine itself is specialty-agnostic.

## How a turn works

```mermaid
flowchart LR
    Q(["You ask"]) --> C["<b>Classify</b><br/>question type, empathy,<br/>which hidden symptom it's about"]
    C --> T["<b>Update trust</b><br/>fixed deltas per label"]
    T --> G["<b>Gate disclosure</b><br/>each symptom has a<br/>trust threshold"]
    G --> W["<b>Write the reply</b><br/>in character, told what<br/>it may and may not say"]
    W --> L["<b>Leak check</b><br/>regenerate once,<br/>then fall back"]
    L --> A(["Patient answers"])
    classDef llm fill:#f6ecd9,stroke:#8a5a0b,color:#1b1e22
    classDef code fill:#e6edf4,stroke:#1f4e79,color:#1b1e22
    class C,W llm
    class T,G,L code
```

<sub>Amber steps use a language model; blue steps are deterministic code.</sub>

The same moment, asked five ways (real engine output, from
[the walkthrough](https://virtualsp.fly.dev/how-it-works)):

| You ask | Trust | Disclosure | Hidden symptom |
|---------|:-----:|:----------:|:--------------:|
| "Have you noticed any changes in your hearing?" | 73 → 78 | full | unlocked |
| "Is anything else going on?" | 73 → 78 | full | stays locked |
| "Your hearing's fine though, right?" | 73 → 63 | partial | unlocked |
| "Any hyperacusis or phonophobia?" | 73 → 68 | partial | unlocked |
| "Okay, quickly, anything with your ears or not?" | 73 → 58 | partial | unlocked |

## See it

<table>
<tr>
<td width="50%"><img src="docs/images/clinic.jpg" alt="The clinic list of patients"><br/><sub><b>The clinic.</b> Pick a patient and read their chart.</sub></td>
<td width="50%"><img src="docs/images/how-it-works.jpg" alt="The interactive walkthrough showing the state machine at work"><br/><sub><b>Under the hood.</b> Step through a real encounter, decision by decision.</sub></td>
</tr>
</table>

## Try it

1. Open **[virtualsp.fly.dev](https://virtualsp.fly.dev)**.
2. In **Settings → Model provider**, choose Gemini or Groq and paste a free key. Gemini needs no
   credit card ([guide](docs/api-keys.md)). The key stays in your browser tab and is never stored on the server.
3. Pick a patient, read the chart, and take the history: type, or click the mic to dictate.
4. End the encounter to see what you uncovered, what you missed, and how trust moved.

## What makes the patient feel real

- **A character, not a symptom list.** The prompt is built from the case: persona, setting,
  temperament, touchy subjects, and exam findings to act out when you examine them.
- **Conversational rules.** Answer what was asked and stop; don't re-list symptoms; small talk gets
  small talk; ask questions back ("Is this a stroke?").
- **It knows what it's hiding.** Withheld symptoms are named to the model so it hedges ("I don't
  know... maybe?") instead of flatly denying them, and the leak check catches slips.
- **Questions in your own words.** The classifier recognises which hidden symptom a question is
  about however it's phrased, so "any changes in your hearing?" reaches "sounds are really loud".
- **The whole conversation as chat turns.** The model sees what it already said, so it doesn't repeat
  itself.

| Trust | Behavior |
|-------|----------|
| > 0.7 | Full disclosure, clear timelines |
| 0.4 – 0.7 | Answers what's asked, vague on specifics and timing |
| 0.2 – 0.4 | Minimal responses |
| < 0.2 | Refusal, topic changes, may leave |

## Cases

<details>
<summary><b>Twelve cases</b> (diagnoses are spoilers; trainees only see the presentation)</summary>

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

</details>

Cases are JSON files in `data/cases/`. Running locally, the RAG Case Lab can also generate cases at
runtime from a knowledge corpus.

During an encounter, request studies in chat, then open **Labs/Imaging** to see their results.
Named requests such as “CBC and BMP” unlock all matching studies defined in the case; “labs” or
“blood work” unlocks the case's lab studies, and “imaging” unlocks its imaging studies. A named
test with a generic label (“CBC labs” or “MRI scan”) stays limited to that test. Unavailable tests
unlock nothing, and repeated requests keep existing results without another notification.

## Model providers

VirtualSP is **bring-your-own-key**: each user's key travels only with their own requests, so the
hosted site costs almost nothing to run and nobody spends anyone else's credits.

| Provider | Free tier | Default model |
|----------|-----------|---------------|
| Google Gemini | Yes, no card needed (recommended) | `gemini-flash-lite-latest` |
| Groq | Yes | `openai/gpt-oss-120b` |

These are the two providers that have been tested end to end, so they are the only ones offered;
the server rejects requests for any other. Either default model can be overridden in Settings.

## Run it locally

Requires Python 3.11+.

```bash
./run.sh    # creates a venv, installs requirements-local.txt, serves http://localhost:8000
```

`requirements-local.txt` is the full stack including RAG; `requirements.txt` is the lean runtime the
deployment uses. For Windows or manual setup, see the [setup guide](docs/setup.md).

<details>
<summary><b>Configuration</b></summary>

Copy `.env.example` to `.env`. The settings that matter most:

| Variable | Purpose |
|----------|---------|
| `SESSION_SECRET` | Signs session tokens. Required when deploying (`openssl rand -hex 32`). |
| `RAG_ENABLED` | `true` locally, `false` on the deployment |
| `RAG_TOP_K`, `RAG_MIN_SCORE`, `RAG_DEBUG_SOURCES` | Retrieval tuning and debug output |

</details>

<details>
<summary><b>RAG knowledge index</b></summary>

Build the index from PDFs in `data/knowledge/raw`, then try a dynamic case:

```bash
python scripts/build_knowledge_index.py
./scripts/demo_rag_mvp.sh
```

The RAG layer also accepts user-uploaded corpora through the API (TTL-based, with size limits).

</details>

## Deployment

The site runs on [Fly.io](https://fly.io). Every push to `master` runs the tests and, if they pass,
deploys automatically. Encounter state never lives on the server: it travels in an HMAC-signed token
held by the browser, so a trainee can't edit their own trust score and any machine can serve any
turn. See [docs/deployment.md](docs/deployment.md).

<details>
<summary><b>API</b></summary>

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
| `/api/transcribe` | POST | Server-side Whisper (needs a server OpenAI key; the web UI dictates in the browser instead) |
| `/api/admin/rag/status` | GET | RAG health check |

Sessions are stateless: `/api/session/start` returns a signed `session` token, each call sends it
back, and `/api/session/turn` returns a refreshed one. If the model provider fails, the turn returns
502 without a new token, so the encounter is unchanged and the client can resend. Credentials travel
in the `X-LLM-Provider`, `X-LLM-Api-Key`, `X-LLM-Model`, and `X-LLM-Base-Url` headers. Interactive
docs are at `http://localhost:8000/docs`.

</details>

<details>
<summary><b>Project structure</b></summary>

```
VirtualSP/
├── src/
│   ├── models/         # PatientState, Case definitions
│   ├── engine/         # DialogueEngine, ResponseGenerator (patient prompt)
│   ├── classifiers/    # UtteranceClassifier
│   ├── rag/            # KnowledgeRetriever, CaseBuilder
│   ├── evaluation/     # The four validation studies
│   └── api/            # FastAPI endpoints, session tokens
├── web/                # Clinic UI and the How it works page
├── data/cases/         # JSON case files
├── experiments/        # Validation study configurations
├── scripts/            # Study runners, index building, walkthrough data, RAG demo
├── tests/              # Unit and integration tests
├── docs/               # Setup, deployment, API key guide, API reference
├── Dockerfile, fly.toml
└── app.py              # Production entrypoint
```

</details>

## Testing

```bash
pytest tests/ -v                  # everything
pytest tests/ -k "disclosure"     # by keyword
```

Covers state dynamics, disclosure gating, guardrails, RAG retrieval and dynamic cases, session
tokens, API integration, and transcript export. CI runs on every push and pull request.

## Evaluation

Four experiments on six randomly sampled development cases test whether explicit relational
state makes disclosure respond to starting attitude and communication history. Experiments 1–3
compare a static prompted LLM, qualitative-state VirtualSP and quantitative-state VirtualSP.
The comparators receive behavioral cues but decide whether to withhold; the quantitative
system implements an explicit disclosure policy. Experiment 4 compares its enforcement layers.

Every experiment uses Gemini 3.5 Flash-Lite and Claude Haiku 5.5, three clinician wordings,
and three repetitions per wording. Scoring is automated, with no human evaluation.

| Experiment | Varies | Finding |
|---|---|---|
| 1. Starting attitude | Low / medium / high initial attitude | Quantitative patients disclosed in no low-start and all high-start conversations with both models; medium-start disclosure was 17% with Gemini and 93% with Claude |
| 2. Communication history | Neutral / supportive / damaging / repair | Quantitative disclosure responded to communication; the supportive effect was +0.83 with Gemini but −0.26 with Claude because of classifier behavior; repair did not restore disclosure |
| 3. Assigned trust and frustration | Low/high trust crossed with low/high frustration | Trust changed quantitative disclosure by +1.00, versus less than 0.01 in the comparators; frustration had little effect on tone |
| 4. Enforcement ablation | Memory only / prompt permissions / full enforcement | Closed-gate leakage was 96%/100% with memory only, 0%/41% with prompt permissions (Gemini/Claude), and 0% with full enforcement; every variant answered every open-gate probe |

These descriptive results show enforceable disclosure control; they do not establish clinical
realism or educational benefit. See the [study summary](docs/validation-studies.md),
[transcripts and scores](experiments/results/), and [configurations and run instructions](experiments/README.md).

---

<div align="center">
<sub>Supported by the <a href="https://acceleratelearning.stanford.edu/">Stanford Accelerator for Learning</a>.</sub>
</div>
