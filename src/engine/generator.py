"""
Response Generator

Generates patient responses constrained by current state.
The LLM generates natural language, but WHAT it says is determined by state.
"""

import os
from typing import Optional, List, Tuple
import json
from ..models.state import PatientState, DisclosureLevel
from ..models.case import Case
from ..classifiers.classifier import UtteranceClassification


class ResponseGenerator:
    """
    Generates patient responses within state constraints.
    
    Key principle: State determines WHAT can be said.
    LLM determines HOW it's said (naturalistic phrasing).
    """
    
    GENERATION_PROMPT = """You are playing a standardized patient in a medical training simulation.

PATIENT PROFILE:
Name: {patient_name}
Age: {patient_age}
Presenting complaint: {chief_complaint}
Health literacy: {literacy_level}
{rag_context_section}
CURRENT STATE (internal, hidden from trainee):
- Trust level: {trust_level} ({trust_description})
- Disclosure level: {disclosure_level}
- Emotional state: {emotional_state}
{emotional_event_instruction}

WHAT YOU CAN DISCLOSE THIS TURN:
{disclosure_instructions}

BEHAVIORAL CONSTRAINTS:
{behavioral_constraints}

CONVERSATION SO FAR:
{conversation_history}

TRAINEE JUST SAID:
{trainee_utterance}

Generate a realistic patient response. Stay in character. Your response should:
1. Match your health literacy level
2. Reflect your current emotional state
3. Only reveal information you're allowed to disclose
4. Sound natural, not like a medical textbook

Respond only with the patient's spoken words, nothing else."""

    def __init__(self, llm_client=None, provider: str = "openai", model: str = None, retriever=None):
        self.llm_client = llm_client
        self.provider = provider
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.2")
        self.retriever = retriever  # VectorKnowledgeRetriever or None
    
    async def generate(
        self,
        state: PatientState,
        trainee_utterance: str,
        classification: UtteranceClassification,
        newly_disclosed: List[str],
        emotional_event: Optional[str],
        case: Case,
    ) -> Tuple[str, List[dict]]:
        """
        Generate a patient response constrained by state.

        Returns:
            (response_text, rag_sources) where rag_sources is a list of dicts
            with keys: content, relevance, source.  Empty list when RAG is off.
        """
        rag_hits = self._get_rag_hits(
            diagnosis=state.clinical.diagnosis,
            trainee_utterance=trainee_utterance,
        )

        # Build the prompt with state constraints
        prompt = self._build_prompt(
            state=state,
            trainee_utterance=trainee_utterance,
            classification=classification,
            newly_disclosed=newly_disclosed,
            emotional_event=emotional_event,
            case=case,
            rag_hits=rag_hits,
        )

        if self.llm_client:
            response = await self._generate_with_llm(prompt)
        else:
            response = self._generate_fallback(state, newly_disclosed, emotional_event_type=emotional_event)

        rag_sources = [
            {"content": h.content[:400], "relevance": round(h.relevance, 3), "source": h.source}
            for h in rag_hits
        ]
        return response, rag_sources
    
    def _build_prompt(
        self,
        state: PatientState,
        trainee_utterance: str,
        classification: UtteranceClassification,
        newly_disclosed: List[str],
        emotional_event: Optional[str],
        case: Case,
        rag_hits: Optional[List] = None,
    ) -> str:
        """Build the generation prompt with all constraints"""
        
        # Trust description
        trust = state.interpersonal.trust
        if trust >= 0.7:
            trust_desc = "comfortable, willing to share"
        elif trust >= 0.4:
            trust_desc = "somewhat guarded, giving partial information"
        elif trust >= 0.2:
            trust_desc = "mistrustful, giving minimal information"
        else:
            trust_desc = "actively withholding, considering leaving"
        
        # Disclosure level
        disclosure_level = state.interpersonal.get_disclosure_level()
        
        # Emotional state description
        if state.interpersonal.emotional_escalation:
            emotional_desc = "frustrated and upset, may express irritation"
        elif state.interpersonal.frustration > 0.5:
            emotional_desc = "becoming annoyed"
        elif state.interpersonal.rapport_established:
            emotional_desc = "comfortable and open"
        else:
            emotional_desc = "neutral, waiting to see how this goes"
        
        # Emotional event instructions
        emotional_instruction = ""
        if emotional_event == "escalation":
            emotional_instruction = """
IMPORTANT: The patient is experiencing emotional escalation. Your response should:
- Show visible frustration or upset
- May interrupt or express irritation
- Might mention feeling dismissed or not heard
- Could threaten to leave or shut down"""
        elif emotional_event == "rapport_established":
            emotional_instruction = """
IMPORTANT: Rapport has been established. Your response should:
- Be noticeably more open and forthcoming
- May share additional context voluntarily
- Tone becomes warmer and more trusting"""
        elif emotional_event == "trust_breakdown":
            emotional_instruction = """
IMPORTANT: Trust has broken down. Your response should:
- Be very brief or evasive
- May refuse to answer or change topic
- Defensive body language implied in words"""
        
        # Disclosure instructions
        if newly_disclosed:
            disclosed_symptoms = []
            for symptom_name in newly_disclosed:
                for symptom in state.clinical.symptom_timeline:
                    if symptom.name == symptom_name:
                        disclosed_symptoms.append({
                            "symptom": symptom_name,
                            "description": symptom.layperson_description,
                            "onset": symptom.onset,
                        })
            disclosure_instr = f"""You may disclose these NEW symptoms in this response:
{json.dumps(disclosed_symptoms, indent=2)}
Describe them naturally in your own words based on your health literacy level."""
        else:
            if disclosure_level == DisclosureLevel.REFUSING:
                disclosure_instr = "Do NOT disclose any new symptoms. Be evasive or change topic."
            elif disclosure_level == DisclosureLevel.MINIMAL:
                disclosure_instr = "Only give one-word or very brief answers. Don't volunteer information."
            elif disclosure_level == DisclosureLevel.PARTIAL:
                disclosure_instr = "Answer the question but be vague about specifics and timing."
            else:
                disclosure_instr = "You can elaborate on previously disclosed symptoms, but no new ones unless asked specifically."
        
        # Behavioral constraints based on classification
        constraints = []
        if classification.question_type.value == "leading":
            constraints.append("The question was leading - you might push back or give a non-answer")
        if classification.uses_jargon:
            constraints.append("The trainee used medical jargon - you might ask what they mean or look confused")
        if classification.repeats_question:
            constraints.append("This question was already asked - you might show mild annoyance")
        if classification.empathy_level.value == "dismissive":
            constraints.append("The trainee was dismissive - you feel less heard")
        
        behavioral_str = "\n".join(f"- {c}" for c in constraints) if constraints else "No special constraints."
        
        # Conversation history (last 6 turns)
        history = state.conversation_history[-6:] if state.conversation_history else []
        history_str = "\n".join(f"{m['role'].capitalize()}: {m['content']}" for m in history) or "No previous conversation."
        
        # Literacy level
        lit = state.interpersonal.health_literacy
        if lit >= 0.7:
            lit_level = "high - can use some medical terms correctly"
        elif lit >= 0.4:
            lit_level = "moderate - uses everyday language"
        else:
            lit_level = "low - uses simple words, may struggle to describe symptoms"
        
        # RAG context (optional — empty string when retriever is unavailable)
        rag_section = self._format_rag_context(rag_hits or [])

        return self.GENERATION_PROMPT.format(
            patient_name=case.persona.name if case.persona else "Patient",
            patient_age=case.persona.age if case.persona else 50,
            chief_complaint=case.chief_complaint,
            literacy_level=lit_level,
            rag_context_section=rag_section,
            trust_level=f"{trust:.2f}",
            trust_description=trust_desc,
            disclosure_level=disclosure_level.value,
            emotional_state=emotional_desc,
            emotional_event_instruction=emotional_instruction,
            disclosure_instructions=disclosure_instr,
            behavioral_constraints=behavioral_str,
            conversation_history=history_str,
            trainee_utterance=trainee_utterance,
        )

    def _get_rag_hits(self, diagnosis: str, trainee_utterance: str) -> List:
        """Retrieve relevant chunks from the vector store. Returns [] on failure."""
        if self.retriever is None:
            return []
        try:
            import types
            query = f"{diagnosis} {trainee_utterance}"
            raw_hits = self.retriever.query_clinical(query, top_k=3)
            # query_clinical returns dicts; wrap as SimpleNamespace so the
            # rest of the generator can use attribute access (h.content etc.)
            return [types.SimpleNamespace(**h) for h in raw_hits]
        except Exception as e:
            print(f"[RAG] Context retrieval error: {e}")
            return []

    def _format_rag_context(self, hits: List) -> str:
        """Format RAG hits as a prompt section string."""
        if not hits:
            return ""
        lines = [f"- {h.content[:300].strip()}  [{h.source}]" for h in hits]
        return (
            f"\nRELEVANT CLINICAL LITERATURE (use only for authentic symptom phrasing):\n"
            + "\n".join(lines) + "\n"
        )
    
    async def _generate_with_llm(self, prompt: str) -> str:
        """Generate response using LLM"""
        try:
            if self.provider in ["ollama", "huggingface"]:
                response = await self.llm_client.chat_completions_create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=300,
                )
                return response["message"]["content"].strip()
            elif self.provider in ["openai", "llama_cpp"]:
                model_name = self.model or ("gpt-4o-mini" if self.provider == "openai" else "tinyllama")
                response = await self.llm_client.chat.completions.create(
                    model=model_name,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=300,
                )
                return response.choices[0].message.content.strip()
            else:  # anthropic
                response = await self.llm_client.messages.create(
                    model="claude-3-opus-20240229",
                    max_tokens=300,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.content[0].text.strip()
        except Exception as e:
            print(f"LLM generation error: {e}")
            return "I'm sorry, I'm having trouble explaining that right now."
    
    def _generate_fallback(
        self,
        state: PatientState,
        newly_disclosed: List[str],
        emotional_event_type: Optional[str],
    ) -> str:
        """Fallback generation without LLM"""
        if emotional_event_type == "escalation":
            return "Look, I'm trying to explain what's wrong with me, but I don't feel like you're really listening."
        
        if emotional_event_type == "trust_breakdown":
            return "I... I'd rather not say."
        
        if newly_disclosed:
            return f"Well, now that you mention it, I've also noticed some {newly_disclosed[0].replace('_', ' ')}."
        
        disclosure = state.interpersonal.get_disclosure_level() if hasattr(state, 'interpersonal') else DisclosureLevel.PARTIAL
        
        if disclosure == DisclosureLevel.REFUSING:
            return "I don't want to talk about that."
        elif disclosure == DisclosureLevel.MINIMAL:
            return "Maybe."
        elif disclosure == DisclosureLevel.PARTIAL:
            return "I guess so, I'm not really sure about the details."
        else:
            return "Yes, I can tell you more about that."
