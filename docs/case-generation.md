# Custom models and case generation

## Implementation plan

1. Give each encounter its own model client and state. Accept per-request model IDs and secret API keys, preserving local defaults. Use one adapter for classification, patient replies, and synthesis.
2. Add a case synthesis service that turns a chief complaint into a validated case. Automatically use uploaded material when present, with bounded output, disclosure thresholds, and one validation retry.
3. Extract and index uploads once, retrieve relevant excerpts, validate source IDs, and show provenance in the preview. Reject unreadable or unrelated material rather than quietly generating an ungrounded case.
4. Cache the validated preview and start that exact case. Keep case truth fixed throughout the encounter. Add UI controls, credential cleanup, and regression coverage.

These steps are implemented. The legacy deterministic `/api/cases/rag/preview` and `/api/session/start_rag` endpoints remain available for existing integrations; the Case Lab uses the new synthesis endpoints.

## Using the app

In **Settings**, choose Ollama or llama.cpp to use a running local model. For OpenAI or Anthropic, enter your API key and model ID, then save settings. OpenAI can use the server's `OPENAI_MODEL` default; Anthropic requires a model ID or `ANTHROPIC_MODEL`. Use a text generation model available to your account. Settings apply to new encounters and previews.

In **Case Lab**, enter a chief complaint, such as “My right hand has been numb since yesterday.” The chief complaint is required in every case.

- **Without files:** generate directly from the complaint. No corpus or knowledge index is required.
- **With files:** automatically retrieve relevant excerpts from your uploads and use them to ground the case. Supported formats are text-based PDFs, TXT, Markdown, RST, JSON, CSV, and LOG. Scanned PDFs require OCR before upload. The preview displays supporting excerpts and page numbers.

Select difficulty and persona, generate a preview, review it, and choose **Start Previewed Encounter**. Starting does not call the case generator again. Changed prompt, persona, difficulty, or files require a new preview. Generated cases are temporary and do not modify the curated library.

The heuristic provider can run existing cases but cannot synthesize new ones. An unavailable model produces an actionable error. Schema and citation validation do not establish medical correctness: generated cases need educator review. Current generated packets cover history-taking, symptoms, persona, questions, and key findings; they do not synthesize lab/imaging studies.

## API

`POST /api/cases/generate` accepts:

```json
{
  "case_query": "My right hand has been numb since yesterday",
  "difficulty": 6,
  "persona_preset": "guarded",
  "provider": "ollama",
  "model": "llama3.2"
}
```

Cloud requests can include `api_key`. It is not returned or written to disk. To include material, first upload multipart `files` to `/api/cases/rag/upload_corpus`, then send its `corpus_id` to `/api/cases/generate`. The server infers whether to retrieve from the presence of `corpus_id`; no mode selection is needed. Upload responses include `chunks_indexed`. A materials request without relevant excerpts returns HTTP 400.

The generation response includes `preview_id`, case metadata, symptoms, supporting excerpts, and expiry. Start the exact result with:

```json
{
  "preview_id": "the-returned-preview-id",
  "provider": "ollama",
  "model": "llama3.2"
}
```

Send this to `POST /api/session/start_generated`. Include `api_key` again for a cloud encounter: preview storage never retains credentials. Existing `/api/session/start` and `/api/session/start_rag` also accept `provider`, `model`, and `api_key`.

## How the chief complaint guides generation

The chief complaint is sent verbatim as `chief_complaint` in the model's structured input, alongside difficulty and persona style. The prompt asks the model to choose a plausible diagnosis while preserving the requested symptoms and time course, then produce a fictional persona, symptom history, red flags, expected questions, and key findings. The generated opening can paraphrase the complaint in patient language.

When files are attached, their text is extracted and chunked once. The complaint itself is the retrieval query; no model first rewrites it or predicts a diagnosis for the search. The uploaded corpus currently uses keyword-overlap retrieval, returning up to four sufficiently matching chunks by default. Their excerpts (up to 2,500 characters each) accompany the original complaint in the generation prompt. The model is instructed to ground clinical facts in these excerpts and cite their chunk IDs. If no excerpts match, generation stops with an error.

Validation checks the output structure, numeric bounds, unique symptom names, and whether cited IDs belong to the supplied excerpts. It retries once if invalid. These checks do not prove that every clinical claim is supported or that the generated complaint preserves every detail. Keyword retrieval can also miss synonyms such as “pins and needles” versus “paresthesia.” The preview is the review point before the generated case becomes fixed encounter truth.

## Credentials and temporary storage

Model preferences persist in browser local storage. API keys stay in tab memory and the active server client's memory. Switching providers clears the key input; resetting settings clears it too. The application does not log provider exception bodies or echo validation input. User-provided OpenAI and Anthropic keys go only to their official endpoints. For a custom local OpenAI-compatible endpoint, use `llama_cpp` and its server-side configuration.

OpenAI calls use the [Responses API](https://developers.openai.com/api/reference/python/resources/responses/methods/create) with `store=False`; Anthropic calls use the [Messages API](https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python). Cloud requests send the complaint and selected excerpts to the chosen provider. Speech transcription retains its existing server configuration and does not use the encounter's key.

`RAG_CORPUS_TTL_SECONDS` (default 3600) controls upload/preview expiry and idle session cleanup. A periodic sweep runs every minute. Deleting a session closes its client immediately; shutdown closes clients and removes uploads. State is process-local, so run a single worker. Restarting loses previews and sessions. The prototype has no user accounts; opaque session, corpus, and preview IDs act as bearer capabilities. Use a trusted deployment with HTTPS when sending keys remotely.

Direct server filesystem corpus paths are disabled by default. Existing trusted local integrations can explicitly set `ALLOW_SERVER_CORPUS_PATHS=true`; browser users should upload files.

## Verification

```bash
python -m pip install -r requirements.txt
python -m pytest tests/ -q
node --check web/app.js
node --test tests/test_case_lab_ui.cjs
```

Tests use mocked providers and do not spend API credits. They verify provider/model routing, credential isolation and redaction, validation retry, source grounding, upload validation, preview identity, and session isolation. A live provider smoke test and educator assessment remain necessary to evaluate model-specific case quality.
