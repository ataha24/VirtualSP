# Deploying

VirtualSP runs on [Fly.io](https://fly.io) as a single small container at
**https://virtualsp.fly.dev**. The deployed instance is **bring-your-own-key**: it holds no model
credentials of its own, so it costs very little to run.

## How a change goes live

1. Push (or merge a pull request) to `master`.
2. **Run Tests** (`.github/workflows/test.yml`) runs the test suite.
3. If it passes, **Deploy** (`.github/workflows/deploy.yml`) runs `flyctl deploy --remote-only`.

The deploy workflow authenticates with a `FLY_API_TOKEN` repository secret: a deploy token scoped to
the `virtualsp` app, valid for one year. To replace it:

```bash
fly tokens create deploy -a virtualsp -x 8760h | gh secret set FLY_API_TOKEN
```

You can also deploy by hand from the repository root with `fly deploy`, or re-run the latest deploy
from the Actions tab (**Deploy → Run workflow**).

## What differs from running locally

| Concern | Local | Deployed |
|---|---|---|
| Encounter state | Signed token held by the browser | Same |
| RAG dynamic cases | Enabled, ChromaDB or TF-IDF | Disabled (`RAG_ENABLED=false`) |
| Corpus upload | Available | Unavailable |
| Voice dictation | Browser speech recognition | Same |
| Model credentials | `.env` on your machine, or per-user | Supplied per-request by each user |

The 12 predefined cases, the trust/frustration state machine, the utterance classifier, and
transcript export all behave identically in both environments.

### Encounter state

`src/api/session_token.py` serializes the mutable part of the encounter, signs it with HMAC-SHA256,
and returns it to the browser, which sends it back on the next turn. Any machine can therefore serve
any turn, and machines can stop when idle without losing anything. The signature means a trainee
cannot edit their own trust score or mark symptoms as already disclosed: a tampered token is
rejected with a 401.

This is why `SESSION_SECRET` matters: it is set as a Fly secret, shared by every machine. Rotating
it invalidates every in-flight encounter.

```bash
fly secrets set SESSION_SECRET=$(openssl rand -hex 32)
```

## Configuration

- **`Dockerfile`** copies an explicit allowlist (`app.py`, `requirements.txt`, `src/`, `web/`,
  `data/cases/`). Local secrets such as `.env` can never end up in the image.
- **`.dockerignore`** keeps `.env` and the ~100 MB of RAG data out of the build context, which is
  uploaded to Fly's remote builder.
- **`fly.toml`** runs a 512 MB shared-CPU machine in `sjc` that stops when idle and starts on the
  next request (a cold start takes a couple of seconds).
- **`requirements.txt`** is deliberately minimal. The RAG stack (`chromadb`,
  `sentence-transformers`, and transitively `torch`) lives in `requirements-local.txt`.

`RAG_ENABLED=false` and `RAG_DEBUG_SOURCES=false` are set in the image. Do **not** set
`OPENAI_API_KEY` or `ANTHROPIC_API_KEY` as Fly secrets: the server would fall back to your key
whenever a visitor has not supplied one, and a public URL would spend your credits.

## Verifying a deployment

```bash
curl -s https://virtualsp.fly.dev/api/cases | head -c 200
curl -s https://virtualsp.fly.dev/api/admin/rag/status
fly status -a virtualsp
fly logs -a virtualsp
```

The first should list the 12 cases; the second should report `{"enabled": false, ...}`.

## Local development is unchanged

```bash
pip install -r requirements-local.txt
./run.sh
```
