"""
FastAPI Application for SP Simulation

Provides REST endpoints for:
- Session management
- Turn processing
- State inspection (debug)
- Transcript export
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
from pathlib import Path
import os
import json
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

# Store active sessions (in production, use Redis or database)
sessions: Dict[str, dict] = {}

# ── RAG globals ───────────────────────────────────────────────────────────────
_vector_store = None
_retriever = None
_rag_ingest_running = False


def _init_rag() -> None:
    """
    Initialise the vector store and retriever.
    Called once at startup.  Does NOT fetch remote URLs — that requires
    an explicit POST /api/rag/ingest call.
    """
    global _vector_store, _retriever
    try:
        from ..rag.vector_store import VectorStore
        from ..rag.retriever import VectorKnowledgeRetriever

        _vector_store = VectorStore()
        _vector_store.initialize()
        _retriever = VectorKnowledgeRetriever(vector_store=_vector_store)
        counts = _vector_store.get_collection_counts()
        total = sum(counts.values())
        if total:
            print(f"[RAG] Loaded existing store — {counts['clinical']} clinical, {counts['ethics']} ethics chunks")
        else:
            print("[RAG] Vector store is empty — call POST /api/rag/ingest to populate")
    except Exception as e:
        print(f"[RAG] Initialisation failed: {e}. RAG context will be unavailable.")
        _vector_store = None
        _retriever = None


@app.on_event("startup")
async def startup_event() -> None:
    _init_rag()


# Pydantic models for API
class StartSessionRequest(BaseModel):
    case_id: str
    trainee_id: Optional[str] = "anonymous"
    provider: Optional[str] = None
    model: Optional[str] = None


class StartSessionResponse(BaseModel):
    session_id: str
    patient_name: str
    opening_statement: str


class TurnRequest(BaseModel):
    session_id: str
    trainee_utterance: str


class TurnResponse(BaseModel):
    patient_response: str
    turn_number: int
    classification: Optional[dict] = None
    state_changes: Optional[dict] = None
    emotional_event: Optional[str] = None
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
_engine = None
_cases = {}


def get_engine():
    """Lazy initialization of dialogue engine"""
    global _engine
    if _engine is None:
        from ..classifiers.classifier import UtteranceClassifier
        from ..engine.engine import DialogueEngine
        from ..engine.generator import ResponseGenerator
        
        # Initialize LLM client based on provider
        provider = os.getenv("DEFAULT_LLM_PROVIDER", "openai")
        llm_client = None
        model = None
        
        if provider == "openai":
            try:
                import openai
                llm_client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
                print("🔑 Using OpenAI API")
            except:
                pass
        elif provider == "anthropic":
            try:
                import anthropic
                llm_client = anthropic.AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
                print("🔑 Using Anthropic API")
            except:
                pass
        elif provider == "huggingface":
            try:
                from ..engine.huggingface_client import HuggingFaceClient
                model = os.getenv("HUGGINGFACE_MODEL", "meta-llama/Llama-3.1-8B-Instruct:fastest")
                llm_client = HuggingFaceClient(model_name=model)
                print(f"🤗 Using Hugging Face with model '{model}'")
            except Exception as e:
                print(f"⚠️  Failed to load Hugging Face model: {e}")
                pass
        
        if not llm_client:
            print("⚠️  No LLM client configured, using heuristic fallbacks")
        
        classifier = UtteranceClassifier(llm_client=llm_client, provider=provider, model=model)
        generator = ResponseGenerator(llm_client=llm_client, provider=provider, model=model, retriever=_retriever)
        _engine = DialogueEngine(classifier=classifier, generator=generator)

    return _engine


def create_engine(provider: Optional[str] = None, model: Optional[str] = None):
    """Create a new DialogueEngine instance using the same logic as get_engine but
    without touching the global cached engine. This allows per-session provider overrides.
    """
    from ..classifiers.classifier import UtteranceClassifier
    from ..engine.engine import DialogueEngine
    from ..engine.generator import ResponseGenerator

    provider = provider or os.getenv("DEFAULT_LLM_PROVIDER", "openai")
    llm_client = None
    resolved_model = model

    if provider == "openai":
        try:
            import openai
            llm_client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        except Exception:
            llm_client = None
    elif provider == "anthropic":
        try:
            import anthropic
            llm_client = anthropic.AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        except Exception:
            llm_client = None
    elif provider == "huggingface":
        try:
            from ..engine.huggingface_client import HuggingFaceClient
            resolved_model = resolved_model or os.getenv("HUGGINGFACE_MODEL", "meta-llama/Llama-3.1-8B-Instruct:fastest")
            llm_client = HuggingFaceClient(model_name=resolved_model)
        except Exception:
            llm_client = None

    if not llm_client:
        # Fall back to no-client (heuristic behaviour)
        resolved_model = None

    classifier = UtteranceClassifier(llm_client=llm_client, provider=provider, model=resolved_model)
    generator = ResponseGenerator(llm_client=llm_client, provider=provider, model=resolved_model, retriever=_retriever)
    return DialogueEngine(classifier=classifier, generator=generator)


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
    
    session_id = str(uuid.uuid4())[:8]
    
    # Initialize engine with case. If request provided a provider/model, create a per-session engine.
    if request.provider:
        engine = create_engine(provider=request.provider, model=request.model)
    else:
        engine = get_engine()

    state = engine.initialize_session(case)
    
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


@app.post("/api/session/turn", response_model=TurnResponse)
async def process_turn(request: TurnRequest):
    """Process a single conversational turn"""
    if request.session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[request.session_id]
    engine = session["engine"]
    
    try:
        result = await engine.process_turn(request.trainee_utterance)
        
        return TurnResponse(
            patient_response=result.patient_response,
            turn_number=session["state"].turn_count,
            classification=result.classification.to_dict(),
            state_changes=result.state_changes,
            emotional_event=result.emotional_event,
            discovered_study=result.discovered_study,
            rag_sources=result.rag_sources or [],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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
    if session_id in sessions:
        del sessions[session_id]
    return {"status": "ok"}


# ── RAG endpoints ─────────────────────────────────────────────────────────────

@app.get("/api/rag/status")
async def rag_status():
    """Return current RAG vector store status."""
    if _vector_store is None:
        return {
            "available": False,
            "reason": "Vector store not initialised (chromadb may not be installed)",
            "collections": {"clinical": 0, "ethics": 0},
            "ingest_running": _rag_ingest_running,
        }
    counts = _vector_store.get_collection_counts()
    return {
        "available": True,
        "populated": _vector_store.is_populated(),
        "collections": counts,
        "total_chunks": sum(counts.values()),
        "ingest_running": _rag_ingest_running,
        "sources": [
            "practicalneurology.com/case-reports",
            "physio-pedia.com/Neurological_Case_Studies",
            "medscape.com/neurology",
            "sciencedirect.com/neurologic-clinics",
            "aan.com/ethics-pdf",
            "jamanetwork.com/jama-ethics",
        ],
    }


async def _run_ingest() -> None:
    """Background task: fetch sources and populate vector store."""
    global _rag_ingest_running
    _rag_ingest_running = True
    try:
        from ..rag.ingestion import ingest_all_sources
        chunks = await ingest_all_sources()
        if _vector_store and chunks:
            added = _vector_store.add_chunks(chunks)
            print(f"[RAG] Ingest complete — {added} chunks added to vector store")
        elif not chunks:
            print("[RAG] Ingest complete — no chunks retrieved (sources may be unreachable)")
    except Exception as e:
        print(f"[RAG] Ingest error: {e}")
    finally:
        _rag_ingest_running = False


@app.post("/api/rag/ingest")
async def rag_ingest(background_tasks: BackgroundTasks):
    """
    Trigger ingestion of all configured medical education URLs.

    This is a non-blocking call — ingestion runs in the background.
    Poll GET /api/rag/status to check progress.
    """
    global _rag_ingest_running
    if _vector_store is None:
        raise HTTPException(
            status_code=503,
            detail="Vector store not available. Ensure chromadb is installed.",
        )
    if _rag_ingest_running:
        return {"status": "already_running", "message": "Ingestion already in progress"}
    background_tasks.add_task(_run_ingest)
    return {
        "status": "started",
        "message": "Ingestion started in background. Poll GET /api/rag/status for progress.",
        "sources_count": 6,
    }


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
