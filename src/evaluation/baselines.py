"""
Baseline Implementations

Provides baseline SP implementations for comparison:
1. Static LLM SP - No state tracking
2. Prompt-Engineered SP - Realism in prompts, no explicit state
"""

from typing import Optional, List
import json


class StaticSPBaseline:
    """
    Static LLM-based SP with no state tracking.
    
    This is the typical "stateless" SP simulation where:
    - Every turn is independent
    - No trust/frustration tracking
    - Full symptom disclosure always available
    - No behavioral consequences
    """
    
    STATIC_PROMPT = """You are a standardized patient for medical training.
    
Patient Information:
- Diagnosis: {diagnosis}
- Chief Complaint: {chief_complaint}
- Symptoms: {symptoms}

Answer the medical trainee's questions naturally. Provide clinically accurate information about your symptoms.
Be cooperative and helpful.

Trainee's question: {trainee_utterance}

Respond as the patient:"""

    def __init__(self, llm_client=None, provider: str = "openai"):
        self.llm_client = llm_client
        self.provider = provider
        self.case = None
        self.conversation_history = []
    
    def initialize_session(self, case):
        """Initialize with case but no state tracking"""
        self.case = case
        self.conversation_history = []
    
    async def process_turn(self, trainee_utterance: str) -> dict:
        """Process turn without state updates"""
        # Build symptom list (all symptoms always available)
        symptoms_str = "\n".join([
            f"- {s.layperson_description} (onset: {s.onset})"
            for s in self.case.symptoms
        ])
        
        prompt = self.STATIC_PROMPT.format(
            diagnosis=self.case.diagnosis,
            chief_complaint=self.case.chief_complaint,
            symptoms=symptoms_str,
            trainee_utterance=trainee_utterance,
        )
        
        if self.llm_client:
            response = await self._generate(prompt)
        else:
            response = self._fallback_response()
        
        self.conversation_history.append({
            "role": "trainee",
            "content": trainee_utterance,
        })
        self.conversation_history.append({
            "role": "patient",
            "content": response,
        })
        
        return {
            "patient_response": response,
            "turn_number": len(self.conversation_history) // 2,
            # No classification or state changes in static baseline
            "classification": None,
            "state_changes": None,
        }
    
    async def _generate(self, prompt: str) -> str:
        try:
            if self.provider == "openai":
                response = await self.llm_client.chat.completions.create(
                    model="gpt-4-turbo-preview",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=300,
                )
                return response.choices[0].message.content.strip()
            else:
                response = await self.llm_client.messages.create(
                    model="claude-3-opus-20240229",
                    max_tokens=300,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.content[0].text.strip()
        except:
            return self._fallback_response()
    
    def _fallback_response(self) -> str:
        return "Yes, I can tell you about my symptoms. What would you like to know?"
    
    def get_transcript(self) -> List[dict]:
        return self.conversation_history


class PromptEngineeringBaseline:
    """
    Prompt-engineered SP with behavioral instructions but no explicit state.
    
    This represents a "better prompting" approach where:
    - Behavior is described in prompt
    - No explicit state machine
    - LLM decides when to be evasive/cooperative
    - Trust/frustration implied but not tracked
    """
    
    ENGINEERED_PROMPT = """You are a realistic standardized patient for medical training. 
You must behave like a real patient, not a cooperative AI assistant.

Patient Information:
- Name: {patient_name}
- Age: {patient_age}
- Diagnosis: {diagnosis} (DO NOT reveal the diagnosis directly)
- Chief Complaint: {chief_complaint}
- Health Literacy: {literacy_level}

Your symptoms (reveal naturally, don't list all at once):
{symptoms}

IMPORTANT BEHAVIORAL GUIDELINES:
1. Be somewhat guarded initially - patients don't open up immediately
2. If the clinician uses medical jargon, ask what they mean
3. If asked leading questions, don't just agree - give your actual experience
4. If the clinician is dismissive, become less forthcoming
5. If the clinician shows empathy, open up more
6. Don't volunteer all symptoms at once - let them be discovered through good questioning
7. If the same question is asked repeatedly, show mild frustration
8. Be vague about timing unless specifically asked

Conversation so far:
{conversation_history}

Trainee: {trainee_utterance}

Respond naturally as {patient_name}:"""

    def __init__(self, llm_client=None, provider: str = "openai"):
        self.llm_client = llm_client
        self.provider = provider
        self.case = None
        self.conversation_history = []
    
    def initialize_session(self, case):
        """Initialize with case"""
        self.case = case
        self.conversation_history = []
    
    async def process_turn(self, trainee_utterance: str) -> dict:
        """Process turn with prompt-engineered behavior"""
        symptoms_str = "\n".join([
            f"- {s.layperson_description} (onset: {s.onset})"
            for s in self.case.symptoms
        ])
        
        history_str = "\n".join([
            f"{m['role'].capitalize()}: {m['content']}"
            for m in self.conversation_history[-6:]  # Last 3 turns
        ]) or "No previous conversation."
        
        literacy = self.case.persona.health_literacy if self.case.persona else 0.5
        lit_description = (
            "high - uses some medical terms" if literacy > 0.7 else
            "moderate - everyday language" if literacy > 0.4 else
            "low - simple words only"
        )
        
        prompt = self.ENGINEERED_PROMPT.format(
            patient_name=self.case.persona.name if self.case.persona else "Patient",
            patient_age=self.case.persona.age if self.case.persona else 50,
            diagnosis=self.case.diagnosis,
            chief_complaint=self.case.chief_complaint,
            literacy_level=lit_description,
            symptoms=symptoms_str,
            conversation_history=history_str,
            trainee_utterance=trainee_utterance,
        )
        
        if self.llm_client:
            response = await self._generate(prompt)
        else:
            response = self._fallback_response()
        
        self.conversation_history.append({
            "role": "trainee",
            "content": trainee_utterance,
        })
        self.conversation_history.append({
            "role": "patient",
            "content": response,
        })
        
        return {
            "patient_response": response,
            "turn_number": len(self.conversation_history) // 2,
            # No explicit state tracking
            "classification": None,
            "state_changes": None,
        }
    
    async def _generate(self, prompt: str) -> str:
        try:
            if self.provider == "openai":
                response = await self.llm_client.chat.completions.create(
                    model="gpt-4-turbo-preview",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=300,
                )
                return response.choices[0].message.content.strip()
            else:
                response = await self.llm_client.messages.create(
                    model="claude-3-opus-20240229",
                    max_tokens=300,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.content[0].text.strip()
        except:
            return self._fallback_response()
    
    def _fallback_response(self) -> str:
        return "I suppose I can tell you a bit more..."
    
    def get_transcript(self) -> List[dict]:
        return self.conversation_history


async def run_baseline_comparison(case, trainee_utterances: List[str], llm_client=None):
    """
    Run same conversation through all three systems for comparison.
    Returns transcripts and metrics from each.
    """
    from ..engine.engine import DialogueEngine
    from ..classifiers.classifier import UtteranceClassifier
    from ..engine.generator import ResponseGenerator
    
    results = {}
    
    # 1. Static baseline
    static = StaticSPBaseline(llm_client)
    static.initialize_session(case)
    static_responses = []
    for utterance in trainee_utterances:
        result = await static.process_turn(utterance)
        static_responses.append(result)
    results["static"] = {
        "transcript": static.get_transcript(),
        "responses": static_responses,
    }
    
    # 2. Prompt-engineered baseline
    engineered = PromptEngineeringBaseline(llm_client)
    engineered.initialize_session(case)
    engineered_responses = []
    for utterance in trainee_utterances:
        result = await engineered.process_turn(utterance)
        engineered_responses.append(result)
    results["prompt_engineered"] = {
        "transcript": engineered.get_transcript(),
        "responses": engineered_responses,
    }
    
    # 3. Stateful system
    classifier = UtteranceClassifier(llm_client)
    generator = ResponseGenerator(llm_client)
    stateful = DialogueEngine(classifier, generator)
    stateful.initialize_session(case)
    stateful_responses = []
    for utterance in trainee_utterances:
        result = await stateful.process_turn(utterance)
        stateful_responses.append({
            "patient_response": result.patient_response,
            "classification": result.classification.to_dict(),
            "state_changes": result.state_changes,
            "emotional_event": result.emotional_event,
        })
    results["stateful"] = {
        "transcript": stateful.get_transcript(),
        "responses": stateful_responses,
        "final_state": stateful.get_state_summary(),
    }
    
    return results
