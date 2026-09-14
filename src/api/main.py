"""
FastAPI Application for SP Simulation

Provides REST endpoints for:
- Session management
- Turn processing
- State inspection (debug)
- Transcript export
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, SecretStr, ConfigDict
from typing import Optional, List, Dict, Literal
from pathlib import Path
import os
import json
import tempfile
import shutil
import time
from dotenv import load_dotenv

load_dotenv()

# Initialize FastAPI
app = FastAPI(
    title="Stateful SP Simulation",
    description="Standardized Patient Simulation with Consequence Modeling",
    version="0.1.0",
)

# CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Pydantic's default errors can echo a submitted request (including its key).
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]})


# Store active sessions (in production, use Redis or database)
sessions: Dict[str, dict] = {}


# Pydantic models for API
class ModelSettings(BaseModel):
    provider: Optional[Literal["ollama", "llama_cpp", "openai", "anthropic", "huggingface", "none"]] = None
    model: Optional[str] = Field(default=None, min_length=1, max_length=200)
    api_key: Optional[SecretStr] = Field(default=None, repr=False)


class StartSessionRequest(ModelSettings):
    case_id: str
    trainee_id: Optional[str] = "anonymous"
    difficulty: Optional[int] = None


class StartSessionResponse(BaseModel):
    session_id: str
    patient_name: str
    opening_statement: str


class StartRAGSessionRequest(ModelSettings):
    case_query: str
    difficulty: Optional[int] = 6
    persona_preset: Optional[str] = "guarded"  # cooperative | guarded | anxious
    corpus_file_paths: Optional[List[str]] = None
    corpus_id: Optional[str] = None
    trainee_id: Optional[str] = "anonymous"


class RAGCasePreviewRequest(BaseModel):
    case_query: str
    difficulty: Optional[int] = 6
    persona_preset: Optional[str] = "guarded"
    corpus_file_paths: Optional[List[str]] = None
    corpus_id: Optional[str] = None


class TurnRequest(BaseModel):
    session_id: str
    trainee_utterance: str


class TurnResponse(BaseModel):
    patient_response: str
    turn_number: int
    classification: Optional[dict] = None
    state_changes: Optional[dict] = None
    emotional_event: Optional[str] = None
    debug: Optional[dict] = None
    discovered_study: Optional[str] = None
    rag_sources: Optional[List[dict]] = None


class StateResponse(BaseModel):
    session_id: str
    turn_count: int
    clinical: dict
    interpersonal: dict
    social: dict


class TranscriptEntry(BaseModel):
    role: str
    content: str
    classification: Optional[dict] = None


class TranscriptionResponse(BaseModel):
    text: str
    success: bool
    error: Optional[str] = None


# Initialize components (lazy loading)
_cases = {}
_retriever = None
_vector_store = None          # shared VectorStore instance used by ResponseGenerator
_uploaded_corpora: Dict[str, dict] = {}

RAG_CORPUS_TTL_SECONDS = int(os.getenv("RAG_CORPUS_TTL_SECONDS", "3600"))
RAG_CORPUS_MAX_FILES = int(os.getenv("RAG_CORPUS_MAX_FILES", "12"))
RAG_CORPUS_MAX_FILE_BYTES = int(os.getenv("RAG_CORPUS_MAX_FILE_BYTES", str(8 * 1024 * 1024)))


def build_llm_client(provider: str, model: Optional[str] = None, api_key=None):
    """Resolve a client without mutating process-wide credentials."""
    key = api_key.get_secret_value().strip() if api_key else None
    if provider == "none":
        return None, None
    if provider == "ollama":
        from ..engine.ollama_client import OllamaClient
        return OllamaClient(os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")), model or os.getenv("OLLAMA_MODEL", "llama3.2")
    if provider in {"openai", "llama_cpp"}:
        from openai import AsyncOpenAI
        if provider == "llama_cpp":
            return AsyncOpenAI(api_key=os.getenv("LLAMA_CPP_API_KEY", "local"),
                               base_url=os.getenv("LLAMA_CPP_BASE_URL", "http://127.0.0.1:8080/v1"),
                               timeout=120, max_retries=0), model or os.getenv("LLAMA_CPP_MODEL", "tinyllama")
        key = key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise HTTPException(400, "Provide an OpenAI API key in Settings.")
        # User-supplied keys always go to the official provider endpoint.
        return AsyncOpenAI(api_key=key, base_url="https://api.openai.com/v1", timeout=120, max_retries=0), model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    if provider == "anthropic":
        from anthropic import AsyncAnthropic
        key = key or os.getenv("ANTHROPIC_API_KEY")
        if not key:
            raise HTTPException(400, "Provide an Anthropic API key in Settings.")
        resolved = model or os.getenv("ANTHROPIC_MODEL")
        if not resolved:
            raise HTTPException(400, "Enter an Anthropic model ID in Settings.")
        return AsyncAnthropic(api_key=key, base_url="https://api.anthropic.com", timeout=120, max_retries=0), resolved
    if provider == "huggingface":
        from ..engine.huggingface_client import HuggingFaceClient
        resolved = model or os.getenv("HUGGINGFACE_MODEL", "meta-llama/Llama-3.1-8B-Instruct:fastest")
        return HuggingFaceClient(model_name=resolved), resolved
    raise HTTPException(400, "Unsupported LLM provider.")


def get_engine():
    """Return a fresh stateful engine for each caller."""
    return create_engine()


def create_engine(provider: Optional[str] = None, model: Optional[str] = None, api_key=None, rag_enabled=None):
    """Create an isolated encounter client, classifier, and state machine."""
    if rag_enabled is None:
        rag_enabled = os.getenv("RAG_ENABLED", "true").lower() == "true"
    from ..classifiers.classifier import UtteranceClassifier
    from ..engine.engine import DialogueEngine
    from ..engine.generator import ResponseGenerator
    from ..rag.retriever import create_default_retriever

    provider = provider or os.getenv("DEFAULT_LLM_PROVIDER", "ollama")
    llm_client, resolved_model = build_llm_client(provider=provider, model=model, api_key=api_key)

    if not llm_client:
        # Fall back to no-client (heuristic behaviour)
        resolved_model = None

    classifier = UtteranceClassifier(llm_client=llm_client, provider=provider, model=resolved_model)
    generator = ResponseGenerator(
        llm_client=llm_client, provider=provider, model=resolved_model,
        retriever=get_vector_store() if rag_enabled else None,
    )
    return DialogueEngine(
        classifier=classifier,
        generator=generator,
        retriever=create_default_retriever() if rag_enabled else None,
        rag_enabled=rag_enabled,
    )


def get_retriever():
    global _retriever
    if _retriever is None:
        from ..rag.retriever import create_default_retriever
        _retriever = create_default_retriever()
    return _retriever


def get_vector_store():
    """Return the singleton VectorStore, initialising the backend on first call."""
    global _vector_store
    if _vector_store is None:
        from ..rag.vector_store import VectorStore
        _vector_store = VectorStore()
        _vector_store.initialize()
    return _vector_store


@app.on_event("startup")
async def startup_rag():
    """On server start: initialise the VectorStore and ingest all web sources if empty."""
    if os.getenv("RAG_ENABLED", "true").lower() != "true":
        print("[RAG] RAG disabled via RAG_ENABLED – skipping startup ingestion.")
        return

    print("[RAG] Initialising vector store…")
    store = get_vector_store()   # creates + initialises ChromaDB / TF-IDF backend

    if store.is_populated():
        counts = store.get_collection_counts()
        print(f"[RAG] Vector store already populated: {counts}")
        return

    print("[RAG] Vector store empty – ingesting configured web sources…")
    try:
        from ..rag.ingestion import ingest_all_sources
        chunks = await ingest_all_sources()
        added = store.add_chunks(chunks)
        print(f"[RAG] Startup ingestion complete: {added} chunks added from {len(chunks)} raw chunks.")
    except Exception as exc:
        print(f"[RAG] Startup ingestion failed: {exc}")


def build_rag_case(
    case_query: str,
    difficulty: int = 6,
    persona_preset: str = "guarded",
    corpus_file_paths: Optional[List[str]] = None,
    corpus_id: Optional[str] = None,
):
    from ..rag.case_builder import RAGCaseBuilder
    from ..rag.corpus import build_ephemeral_retriever

    corpus_paths = _resolve_request_corpus_paths(
        corpus_id=corpus_id,
        corpus_file_paths=corpus_file_paths,
    )

    if not corpus_paths:
        builder = RAGCaseBuilder(retriever=get_retriever())
        return builder.build_case(
            query=case_query,
            difficulty=difficulty,
            persona_preset=persona_preset,
        )

    # Build a request-scoped retriever from user-provided corpus files.
    with tempfile.TemporaryDirectory(prefix="virtualsp_user_corpus_") as temp_dir:
        retriever = build_ephemeral_retriever(
            corpus_paths=corpus_paths,
            base_dir=Path(temp_dir),
            top_k=int(os.getenv("RAG_TOP_K", "4")),
            min_score=float(os.getenv("RAG_MIN_SCORE", "0.15")),
        )
        builder = RAGCaseBuilder(retriever=retriever)
        return builder.build_case(
            query=case_query,
            difficulty=difficulty,
            persona_preset=persona_preset,
        )


def _purge_expired_uploaded_corpora() -> None:
    now = time.time()
    expired = []
    for corpus_id, payload in _uploaded_corpora.items():
        created_at = float(payload.get("created_at", 0.0))
        if now - created_at > RAG_CORPUS_TTL_SECONDS:
            expired.append(corpus_id)

    for corpus_id in expired:
        payload = _uploaded_corpora.pop(corpus_id, None)
        if not payload:
            continue
        temp_dir = payload.get("temp_dir")
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)


def _resolve_request_corpus_paths(
    corpus_id: Optional[str],
    corpus_file_paths: Optional[List[str]],
) -> List[str]:
    _purge_expired_uploaded_corpora()
    direct_paths = [p.strip() for p in (corpus_file_paths or []) if p and p.strip()]

    if direct_paths and os.getenv("ALLOW_SERVER_CORPUS_PATHS", "false").lower() != "true":
        raise ValueError("Server corpus paths are disabled. Upload files and use corpus_id instead.")
    if not corpus_id:
        return direct_paths

    payload = _uploaded_corpora.get(corpus_id)
    if not payload:
        raise ValueError("Invalid or expired corpus_id. Re-upload the corpus files and try again.")

    merged = direct_paths + [str(p) for p in payload.get("paths", [])]
    deduped: List[str] = []
    seen = set()
    for path in merged:
        if path in seen:
            continue
        seen.add(path)
        deduped.append(path)
    return deduped


def load_case(case_id: str):
    """Load case from file"""
    global _cases
    if case_id in _cases:
        return _cases[case_id]
    
    from ..models.case import Case
    
    cases_dir = Path(__file__).parent.parent.parent / "data" / "cases"
    
    # Search all JSON files for matching case_id
    for f in cases_dir.glob("*.json"):
        try:
            with open(f) as fp:
                data = json.load(fp)
                # Match by case_id in file OR by filename stem
                if data.get("case_id") == case_id or f.stem == case_id or case_id in f.stem or case_id in data.get("case_id", ""):
                    case = Case.from_json(str(f))
                    _cases[case_id] = case
                    return case
        except:
            continue
    
    return None



# Routes

@app.get("/")
async def root():
    """Serve the web interface"""
    web_dir = Path(__file__).parent.parent.parent / "web"
    return FileResponse(web_dir / "index.html")


@app.get("/api/cases")
async def list_cases():
    """List available cases with full metadata for frontend"""
    cases_dir = Path(__file__).parent.parent.parent / "data" / "cases"
    cases = []
    
    for f in cases_dir.glob("*.json"):
        try:
            with open(f) as fp:
                data = json.load(fp)
                
                # Build briefing/OSCE-style info
                persona = data.get("persona", {})
                briefing = data.get("briefing", {})
                
                cases.append({
                    "case_id": f.stem,
                    "diagnosis": data.get("diagnosis", "Unknown"),
                    "difficulty": data.get("difficulty", 5),
                    # Display fields (vague descriptions for case selection)
                    "display_category": data.get("display_category", "Clinical Case"),
                    "display_presentation": data.get("display_presentation", "Standardized patient encounter"),
                    # Hints for the hint button
                    "hints": data.get("hints", []),
                    # OSCE-style briefing data
                    "briefing": {
                        "patient_name": persona.get("name", "Unknown Patient"),
                        "age": persona.get("age", 0),
                        "gender": persona.get("gender", "Unknown"),
                        "occupation": persona.get("occupation", ""),
                        "chief_complaint_preview": data.get("chief_complaint", "")[:100],
                        "vitals": briefing.get("vitals", {
                            "bp": "138/88 mmHg",
                            "hr": "82 bpm",
                            "rr": "16/min",
                            "temp": "36.8°C",
                            "o2_sat": "98% RA"
                        }),
                        "setting": briefing.get("setting", "Outpatient Neurology Clinic"),
                        "instructions": briefing.get("instructions", [
                            "Take a focused history",
                            "Establish rapport with the patient",
                            "Identify key neurological symptoms"
                        ])
                    }
                })
        except Exception as e:
            print(f"Error loading case {f}: {e}")
            continue
    
    return {"cases": cases}


@app.post("/api/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(audio: UploadFile = File(...)):
    """
    Transcribe audio using Whisper.
    
    Accepts audio files (webm, wav, mp3, m4a, ogg).
    Returns transcribed text.
    """
    try:
        from ..speech.transcriber import get_transcriber
        
        # Read audio data
        audio_data = await audio.read()
        
        # Get file format from filename or content type
        filename = audio.filename or "audio.webm"
        format = filename.split(".")[-1] if "." in filename else "webm"
        
        # Transcribe
        transcriber = get_transcriber()
        text = await transcriber.transcribe(audio_data, format=format)
        
        return TranscriptionResponse(text=text, success=True)
        
    except Exception as e:
        return TranscriptionResponse(text="", success=False, error=str(e))


@app.post("/api/session/start", response_model=StartSessionResponse)
async def start_session(request: StartSessionRequest):
    """Start a new simulation session"""
    import uuid
    
    case = load_case(request.case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case not found: {request.case_id}")
    
    session_id = uuid.uuid4().hex
    
    # Initialize engine with case. If request provided a provider/model, create a per-session engine.
    engine = create_engine(provider=request.provider, model=request.model, api_key=request.api_key)

    state = engine.initialize_session(case, difficulty_override=request.difficulty)
    
    # Store session
    sessions[session_id] = {
        "engine": engine,
        "state": state,
        "case": case,
        "trainee_id": request.trainee_id,
    }
    
    return StartSessionResponse(
        session_id=session_id,
        patient_name=case.persona.name if case.persona else "Patient",
        opening_statement=case.chief_complaint,
    )


@app.post("/api/cases/rag/preview")
async def preview_rag_case(request: RAGCasePreviewRequest):
    """
    Build a dynamic case packet from RAG without starting a session.
    """
    try:
        packet = build_rag_case(
            case_query=request.case_query,
            difficulty=request.difficulty or 6,
            persona_preset=request.persona_preset or "guarded",
            corpus_file_paths=request.corpus_file_paths,
            corpus_id=request.corpus_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    case = packet.case
    return {
        "case_id": case.case_id,
        "query": packet.query,
        "diagnosis": case.diagnosis,
        "localization": case.localization,
        "difficulty": case.difficulty,
        "chief_complaint": case.chief_complaint,
        "symptoms": [
            {
                "name": s.name,
                "description": s.layperson_description,
                "onset": s.onset,
                "requires_trust": s.requires_trust,
                "requires_specific_question": s.requires_specific_question,
            }
            for s in case.symptoms
        ],
        "retrieved_sources": packet.retrieved_sources,
    }


@app.post("/api/session/start_rag", response_model=StartSessionResponse)
async def start_rag_session(request: StartRAGSessionRequest):
    """
    Start a session from a dynamically generated RAG case packet.
    """
    import uuid

    try:
        packet = build_rag_case(
            case_query=request.case_query,
            difficulty=request.difficulty or 6,
            persona_preset=request.persona_preset or "guarded",
            corpus_file_paths=request.corpus_file_paths,
            corpus_id=request.corpus_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    case = packet.case
    session_id = uuid.uuid4().hex

    engine = create_engine(provider=request.provider, model=request.model, api_key=request.api_key)

    state = engine.initialize_session(case, difficulty_override=case.difficulty)
    sessions[session_id] = {
        "engine": engine,
        "state": state,
        "case": case,
        "trainee_id": request.trainee_id,
        "rag_case_query": request.case_query,
        "rag_retrieved_sources": packet.retrieved_sources,
        "rag_corpus_file_paths": request.corpus_file_paths or [],
        "rag_corpus_id": request.corpus_id,
    }

    return StartSessionResponse(
        session_id=session_id,
        patient_name=case.persona.name if case.persona else "Patient",
        opening_statement=case.chief_complaint,
    )


@app.post("/api/session/turn", response_model=TurnResponse)
async def process_turn(request: TurnRequest):
    """Process a single conversational turn"""
    if request.session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[request.session_id]
    session["last_used"] = time.time()
    engine = session["engine"]
    
    try:
        result = await engine.process_turn(request.trainee_utterance)
        include_debug = os.getenv("RAG_DEBUG_SOURCES", "true").lower() == "true"
        debug_payload = None
        if include_debug:
            debug_payload = {
                "retrieval_used": getattr(result, 'retrieval_used', False),
                "retrieved_sources": getattr(result, 'retrieved_sources', []) or [],
                "guardrail_actions": getattr(result, 'guardrail_actions', []) or [],
            }

        state_changes = result.state_changes.copy()
        state_changes["newly_disclosed"] = getattr(result, "newly_disclosed", [])

        return TurnResponse(
            patient_response=result.patient_response,
            turn_number=session["state"].turn_count,
            classification=result.classification.to_dict(),
            state_changes=state_changes,
            emotional_event=result.emotional_event,
            debug=debug_payload,
            discovered_study=getattr(result, 'discovered_study', None),
            rag_sources=getattr(result, 'rag_sources', None),
        )
    except Exception:
        raise HTTPException(status_code=502, detail="Model request failed. Check your provider settings and connection.") from None


@app.get("/api/session/{session_id}/state", response_model=StateResponse)
async def get_session_state(session_id: str):
    """Get current session state (for debugging/evaluation)"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    state = session["state"]
    
    return StateResponse(
        session_id=session_id,
        turn_count=state.turn_count,
        clinical={
            "diagnosis": state.clinical.diagnosis,
            "disclosed_symptoms": list(state.clinical.disclosed_symptoms),
            "total_symptoms": len(state.clinical.symptom_timeline),
            "undisclosed": [s.name for s in state.clinical.get_undisclosed_symptoms()],
        },
        interpersonal={
            "trust": state.interpersonal.trust,
            "frustration": state.interpersonal.frustration,
            "disclosure_level": state.interpersonal.get_disclosure_level().value,
            "emotional_escalation": state.interpersonal.emotional_escalation,
            "rapport_established": state.interpersonal.rapport_established,
        },
        social={
            "stressors": state.social.sdoh_stressors,
        },
    )


@app.get("/api/session/{session_id}/transcript")
async def get_transcript(session_id: str):
    """Export conversation transcript"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    
    return {
        "session_id": session_id,
        "case_id": session["case"].case_id,
        "diagnosis": session["case"].diagnosis,
        "rag_case_query": session.get("rag_case_query"),
        "rag_retrieved_sources": session.get("rag_retrieved_sources", []),
        "rag_corpus_file_paths": session.get("rag_corpus_file_paths", []),
        "rag_corpus_id": session.get("rag_corpus_id"),
        "transcript": session["state"].conversation_history,
        "final_state": session["state"].to_dict(),
    }


@app.get("/api/session/{session_id}/studies")
async def get_studies(session_id: str):
    """Return available labs and imaging for this session's case"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    case = session.get("case")
    
    if not case:
        return {"imaging": [], "labs": []}
    
    studies = getattr(case, 'available_studies', {})
    discovered = session["state"].clinical.discovered_studies
    
    return {
        "imaging": [s for s in studies.get("imaging", []) if s.get("name") in discovered],
        "labs": [s for s in studies.get("labs", []) if s.get("name") in discovered],
    }


@app.delete("/api/session/{session_id}")
async def end_session(session_id: str):
    """End a session and clean up"""
    session = sessions.pop(session_id, None)
    if session:
        close = getattr(session["engine"].generator.llm_client, "close", None)
        if close:
            await close()
    return {"status": "ok"}


@app.get("/api/admin/rag/status")
async def rag_status():
    """RAG index and retriever health status."""
    retriever = get_retriever()
    return retriever.get_status()


@app.post("/api/cases/rag/upload_corpus")
async def upload_rag_corpus(files: List[UploadFile] = File(...)):
    """
    Upload user corpus files for drag-and-drop RAG case generation.
    """
    from ..rag.corpus import SUPPORTED_CORPUS_EXTENSIONS
    import uuid

    _purge_expired_uploaded_corpora()

    if not files:
        raise HTTPException(status_code=400, detail="No files were uploaded.")
    if len(files) > RAG_CORPUS_MAX_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"Too many files. Max allowed is {RAG_CORPUS_MAX_FILES}.",
        )

    temp_dir = Path(tempfile.mkdtemp(prefix="virtualsp_uploaded_corpus_"))
    uploaded_files = []
    stored_paths: List[str] = []

    try:
        for idx, upload in enumerate(files):
            original_name = Path(upload.filename or f"file_{idx}.txt").name
            extension = Path(original_name).suffix.lower()
            if extension not in SUPPORTED_CORPUS_EXTENSIONS:
                raise ValueError(
                    f"Unsupported file type '{extension or '(none)'}' for {original_name}. "
                    f"Supported: {', '.join(sorted(SUPPORTED_CORPUS_EXTENSIONS))}"
                )

            payload = await upload.read(RAG_CORPUS_MAX_FILE_BYTES + 1)
            if not payload:
                continue
            if len(payload) > RAG_CORPUS_MAX_FILE_BYTES:
                raise ValueError(
                    f"File too large: {original_name}. "
                    f"Max size is {RAG_CORPUS_MAX_FILE_BYTES // (1024 * 1024)} MB."
                )

            stored_name = f"{idx}_{original_name}"
            stored_path = temp_dir / stored_name
            stored_path.write_bytes(payload)
            stored_paths.append(str(stored_path))
            uploaded_files.append(
                {
                    "name": original_name,
                    "size_bytes": len(payload),
                }
            )
    except ValueError as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail="Failed to store uploaded corpus files.") from exc

    if not stored_paths:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="All uploaded files were empty.")

    from ..rag.corpus import build_ephemeral_retriever
    from starlette.concurrency import run_in_threadpool
    try:
        retriever = await run_in_threadpool(build_ephemeral_retriever, stored_paths, temp_dir)
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(400, "No readable text could be indexed. Use text-based PDFs or text files; scanned PDFs need OCR.") from None
    corpus_id = uuid.uuid4().hex
    _uploaded_corpora[corpus_id] = {
        "retriever": retriever,
        "paths": stored_paths,
        "files": uploaded_files,
        "created_at": time.time(),
        "temp_dir": str(temp_dir),
    }

    return {
        "corpus_id": corpus_id,
        "files": uploaded_files,
        "expires_in_seconds": RAG_CORPUS_TTL_SECONDS,
        "chunks_indexed": retriever.get_status()["chunks_loaded"],
    }


class GenerateCaseRequest(ModelSettings):
    model_config = ConfigDict(str_strip_whitespace=True)
    case_query: str = Field(min_length=2, max_length=2000)
    corpus_id: Optional[str] = None
    difficulty: int = Field(default=6, ge=1, le=10)
    persona_preset: Literal["cooperative", "guarded", "anxious"] = "guarded"


class StartGeneratedRequest(ModelSettings):
    preview_id: str
    trainee_id: str = "anonymous"


_generated_previews: Dict[str, dict] = {}


def _purge_previews():
    for key, value in list(_generated_previews.items()):
        if time.time() - value["created_at"] > RAG_CORPUS_TTL_SECONDS:
            del _generated_previews[key]


@app.post("/api/cases/generate")
async def generate_case_preview(request: GenerateCaseRequest):
    from ..engine.case_generation import generate_case
    from ..engine.llm import LLMError
    from starlette.concurrency import run_in_threadpool
    import uuid

    _purge_previews()
    provider = request.provider or os.getenv("DEFAULT_LLM_PROVIDER", "ollama")
    client, model = build_llm_client(provider, request.model, request.api_key)
    try:
        hits = []
        if request.corpus_id:
            _resolve_request_corpus_paths(request.corpus_id, None)
            retriever = _uploaded_corpora[request.corpus_id]["retriever"]
            hits = await run_in_threadpool(retriever.retrieve, request.case_query)
            if not hits:
                raise ValueError("No relevant excerpts found. Try a complaint closer to your material or upload more relevant text.")
        case, sources = await generate_case(client, provider, model, request.case_query,
                                             request.difficulty, request.persona_preset, hits)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None
    except LLMError as exc:
        raise HTTPException(502, str(exc)) from None
    finally:
        close = getattr(client, "close", None)
        if close:
            await close()
    mode = "materials" if request.corpus_id else "scratch"
    preview_id = uuid.uuid4().hex
    _generated_previews[preview_id] = {"case": case, "sources": sources,
        "created_at": time.time(), "query": request.case_query, "mode": mode}
    return {"preview_id": preview_id, "case_id": case.case_id, "diagnosis": case.diagnosis,
            "localization": case.localization, "chief_complaint": case.chief_complaint,
            "difficulty": case.difficulty, "mode": mode,
            "symptoms": [{"name": s.name, "description": s.layperson_description, "onset": s.onset} for s in case.symptoms],
            "retrieved_sources": sources, "expires_in_seconds": RAG_CORPUS_TTL_SECONDS,
            "review_note": "AI-generated teaching case. Review clinical coherence before use."}


@app.post("/api/session/start_generated", response_model=StartSessionResponse)
async def start_generated_session(request: StartGeneratedRequest):
    import uuid
    _purge_previews()
    preview = _generated_previews.get(request.preview_id)
    if not preview:
        raise HTTPException(404, "Preview expired or not found. Generate another case.")
    # Case truth was fixed at preview time. No global corpus is needed to start it.
    engine = create_engine(request.provider, request.model, request.api_key, rag_enabled=False)
    case = preview["case"]
    state = engine.initialize_session(case, difficulty_override=case.difficulty)
    session_id = uuid.uuid4().hex
    sessions[session_id] = {"engine": engine, "state": state, "case": case,
        "trainee_id": request.trainee_id, "rag_case_query": preview["query"],
        "rag_retrieved_sources": preview["sources"]}
    return StartSessionResponse(session_id=session_id, patient_name=case.persona.name,
                                opening_statement=case.chief_complaint)


@app.middleware("http")
async def touch_session(request, call_next):
    # JSON bodies are handled by the route; session access paths are touched here.
    parts = request.url.path.split("/")
    if len(parts) > 3 and parts[3] in sessions:
        sessions[parts[3]]["last_used"] = time.time()
    return await call_next(request)


@app.on_event("startup")
async def start_cleanup():
    import asyncio
    async def cleanup():
        while True:
            await asyncio.sleep(60)
            _purge_expired_uploaded_corpora()
            _purge_previews()
            for session_id, session in list(sessions.items()):
                if time.time() - session.setdefault("last_used", time.time()) > RAG_CORPUS_TTL_SECONDS:
                    await end_session(session_id)
    app.state.cleanup_task = asyncio.create_task(cleanup())


@app.on_event("shutdown")
async def stop_cleanup():
    import asyncio
    task = getattr(app.state, "cleanup_task", None)
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    for session_id in list(sessions):
        await end_session(session_id)
    for payload in _uploaded_corpora.values():
        shutil.rmtree(payload["temp_dir"], ignore_errors=True)
    _uploaded_corpora.clear()
    _generated_previews.clear()


# Mount static files for web interface
web_dir = Path(__file__).parent.parent.parent / "web"
if web_dir.exists():
    app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")


# Entry point
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", 8000)),
        reload=os.getenv("DEBUG", "true").lower() == "true",
    )
