#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ ! -x ".venv/bin/python" ]]; then
  echo "Missing .venv. Create it first: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
  exit 1
fi

CASE_QUERY="${1:-posterior circulation syndrome with vertigo, dysphagia, and crossed sensory deficits}"
PROVIDER="${2:-none}"   # none | llama_cpp | ollama | openai | anthropic
MODEL="${3:-tinyllama}"

echo "Building knowledge index..."
.venv/bin/python scripts/build_knowledge_index.py >/tmp/virtualsp_index.log

echo "Starting API..."
APP_LOG=/tmp/virtualsp_mvp_demo.log
rm -f "$APP_LOG"
DEFAULT_LLM_PROVIDER="$PROVIDER" .venv/bin/python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000 >"$APP_LOG" 2>&1 &
APP_PID=$!
trap 'kill $APP_PID >/dev/null 2>&1 || true' EXIT
sleep 3

echo
echo "RAG case preview:"
PREVIEW=$(curl -s -X POST http://127.0.0.1:8000/api/cases/rag/preview \
  -H 'Content-Type: application/json' \
  -d "{\"case_query\":\"$CASE_QUERY\",\"difficulty\":8,\"persona_preset\":\"guarded\"}")
echo "$PREVIEW" | .venv/bin/python -m json.tool

echo
echo "Start RAG session:"
START=$(curl -s -X POST http://127.0.0.1:8000/api/session/start_rag \
  -H 'Content-Type: application/json' \
  -d "{\"case_query\":\"$CASE_QUERY\",\"difficulty\":8,\"persona_preset\":\"guarded\",\"provider\":\"$PROVIDER\",\"model\":\"$MODEL\"}")
echo "$START" | .venv/bin/python -m json.tool
SID=$(echo "$START" | .venv/bin/python -c 'import sys,json; print(json.load(sys.stdin)["session_id"])')

echo
echo "Run one trainee turn:"
TURN=$(curl -s -X POST http://127.0.0.1:8000/api/session/turn \
  -H 'Content-Type: application/json' \
  -d "{\"session_id\":\"$SID\",\"trainee_utterance\":\"Did symptoms begin suddenly and do you choke on liquids?\"}")
echo "$TURN" | .venv/bin/python -m json.tool

echo
echo "Demo complete. API log: $APP_LOG"

