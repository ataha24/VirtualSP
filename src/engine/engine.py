"""
Dialogue Engine

The core state machine that processes each turn.
This is where the magic happens - deterministic, auditable state updates.
"""

from typing import Optional, Tuple, List
from dataclasses import dataclass
import asyncio

from ..models.state import PatientState, DisclosureLevel, Symptom
from ..models.case import Case
from ..classifiers.classifier import UtteranceClassifier, UtteranceClassification
from .generator import ResponseGenerator


@dataclass
class TurnResult:
    """Result of processing a single turn"""
    patient_response: str
    classification: UtteranceClassification
    state_changes: dict
    newly_disclosed: List[str]
    emotional_event: Optional[str] = None  # e.g., "escalation", "rapport_established"
    discovered_study: Optional[str] = None # Name of a lab/imaging study unlocked this turn
    rag_sources: Optional[List[dict]] = None  # RAG chunks used to generate the response
    images: List[str] = None  # List of image filenames for physical findings


class DialogueEngine:
    """
    Stateful dialogue engine for SP simulation.
    
    Key principle: State updates are EXPLICIT and DETERMINISTIC.
    The LLM is used for:
    1. Classification (utterance analysis)
    2. Natural language generation (within state constraints)
    
    The LLM is NOT used for:
    - Deciding behavior (that's the state machine)
    - Determining disclosure (that's gated by trust)
    """
    
    def __init__(
        self,
        classifier: UtteranceClassifier,
        generator: ResponseGenerator,
    ):
        self.classifier = classifier
        self.generator = generator
        self.state: Optional[PatientState] = None
        self.case: Optional[Case] = None
    
    def initialize_session(self, case: Case) -> PatientState:
        """
        Initialize a new session from a case definition.
        Returns the initial patient state.
        """
        self.case = case
        
        # Create symptoms from case
        symptoms = [
            {
                "name": s.name,
                "description": s.layperson_description,
                "onset": s.onset,
                "severity": s.severity,
                "localization_value": s.localization_value,
                "requires_trust": s.requires_trust,
                "requires_specific": s.requires_specific_question,
            }
            for s in case.symptoms
        ]
        
        from ..models.state import create_initial_state
        self.state = create_initial_state(
            diagnosis=case.diagnosis,
            chief_complaint=case.chief_complaint,
            symptoms=symptoms,
            red_flags=case.red_flags,
            initial_trust=case.persona.initial_trust if case.persona else 0.5,
            health_literacy=case.persona.health_literacy if case.persona else 0.5,
            sdoh_stressors=case.persona.sdoh_stressors if case.persona else [],
        )
        
        # Set additional persona characteristics
        if case.persona:
            self.state.interpersonal.emotional_volatility = case.persona.emotional_volatility
            self.state.interpersonal.defensiveness = case.persona.defensiveness
            self.state.interpersonal.anxiety_baseline = case.persona.anxiety_baseline
            self.state.social.sensitive_topics = case.persona.sensitive_topics
        
        self.classifier.reset()
        return self.state
    
    async def process_turn(self, trainee_utterance: str) -> TurnResult:
        """
        Process a single conversational turn.
        
        1. Classify the trainee's utterance
        2. Update patient state based on classification
        3. Determine what can be disclosed
        4. Generate constrained response
        """
        if not self.state:
            raise ValueError("Session not initialized. Call initialize_session first.")
        
        # Get the last patient statement for context
        patient_last = ""
        if self.state.conversation_history:
            for msg in reversed(self.state.conversation_history):
                if msg["role"] == "patient":
                    patient_last = msg["content"]
                    break
        
        # Build conversation context string
        context = self._build_context_string()
        
        # Step 1: Classify the utterance
        classification = await self.classifier.classify(
            trainee_utterance=trainee_utterance,
            patient_last_statement=patient_last,
            conversation_context=context,
        )
        
        # Step 2: Update state based on classification
        state_changes = self._update_state(classification)
        
        # Step 3: Check for emotional events
        emotional_event = self._check_emotional_events()
        
        # Step 4: Determine disclosable symptoms
        newly_disclosed = self._process_disclosure(trainee_utterance, classification)
        
        # Step 5: Generate constrained response
        response, rag_sources = await self.generator.generate(
            state=self.state,
            trainee_utterance=trainee_utterance,
            classification=classification,
            newly_disclosed=newly_disclosed,
            emotional_event=emotional_event,
            case=self.case,
        )

        # Update conversation history
        self.state.conversation_history.append({
            "role": "trainee",
            "content": trainee_utterance,
            "classification": classification.to_dict(),
        })
        self.state.conversation_history.append({
            "role": "patient",
            "content": response,
        })
        self.state.turn_count += 1
        
        # Step 6: Handle study discovery from chat
        discovered_study = None
        if classification.is_imaging_request:
            req_type = (classification.requested_imaging_type or "").lower()
            studies = getattr(self.case, "available_studies", {})
            
            if req_type in ["labs", "blood work", "imaging", "scan"]:
                # Unlock all of that category
                category = "labs" if req_type in ["labs", "blood work"] else "imaging"
                items = studies.get(category, [])
                if items:
                    for item in items:
                        self.state.clinical.disclose_study(item.get("name"))
                    discovered_study = "All Labs" if category == "labs" else "All Imaging"
            else:
                # Combine imaging and labs for easier searching
                all_possible_studies = studies.get("imaging", []) + studies.get("labs", [])
                
                for study in all_possible_studies:
                    study_name = study.get("name", "").lower()
                    if req_type in study_name or study_name in req_type:
                        discovered_study = study.get("name")
                        self.state.clinical.disclose_study(discovered_study)
                        break

        # Step 7: Check for physical finding queries and include images
        images = self._get_physical_finding_images(trainee_utterance)

        return TurnResult(
            patient_response=response,
            classification=classification,
            state_changes=state_changes,
            newly_disclosed=newly_disclosed,
            emotional_event=emotional_event,
            discovered_study=discovered_study,
            rag_sources=rag_sources,
            images=images,
        )

    def _get_physical_finding_images(self, trainee_utterance: str) -> List[str]:
        return []    

    def _update_state(self, classification: UtteranceClassification) -> dict:
        """
        Update patient state based on utterance classification.
        
        THIS IS THE CORE STATE MACHINE.
        All changes are explicit, deterministic, and logged.
        """
        old_trust = self.state.interpersonal.trust
        old_frustration = self.state.interpersonal.frustration
        old_defensiveness = self.state.interpersonal.defensiveness
        
        # Apply trust delta
        trust_delta = classification.get_trust_delta()
        self.state.interpersonal.trust += trust_delta
        
        # Apply frustration delta
        frustration_delta = classification.get_frustration_delta()
        self.state.interpersonal.frustration += frustration_delta
        
        # Defensiveness increases with sensitive topic questions
        if classification.asks_sensitive_topic:
            self.state.interpersonal.defensiveness += 0.1
        
        # Clamp values
        self.state.interpersonal.clamp()
        
        # Log changes
        changes = {
            "trust": {
                "old": old_trust,
                "new": self.state.interpersonal.trust,
                "delta": trust_delta,
            },
            "frustration": {
                "old": old_frustration,
                "new": self.state.interpersonal.frustration,
                "delta": frustration_delta,
            },
            "defensiveness": {
                "old": old_defensiveness,
                "new": self.state.interpersonal.defensiveness,
            },
            "disclosure_level": self.state.interpersonal.get_disclosure_level().value,
        }
        
        return changes
    
    def _check_emotional_events(self) -> Optional[str]:
        """Check for significant emotional events that should affect response"""
        
        # Check for escalation
        if self.state.interpersonal.should_escalate():
            self.state.interpersonal.emotional_escalation = True
            return "escalation"
        
        # Check for rapport establishment (only happens once)
        if (
            not self.state.interpersonal.rapport_established
            and self.state.interpersonal.trust > 0.75
            and self.state.interpersonal.frustration < 0.2
        ):
            self.state.interpersonal.rapport_established = True
            return "rapport_established"
        
        # Check for trust breakdown
        if self.state.interpersonal.trust < 0.2:
            return "trust_breakdown"
        
        return None
    
    def _process_disclosure(
        self,
        trainee_utterance: str,
        classification: UtteranceClassification,
    ) -> List[str]:
        """
        Determine what symptoms to disclose based on:
        1. Current trust level
        2. Whether symptom was specifically asked about
        3. Whether disclosure gate is satisfied
        """
        newly_disclosed = []
        current_trust = self.state.interpersonal.trust
        
        # Get symptoms that could be disclosed at this trust level
        disclosable = self.state.clinical.get_disclosable_symptoms(current_trust)
        
        for symptom in disclosable:
            should_disclose = False
            
            # Symptoms requiring specific questions
            if symptom.requires_specific_question:
                # Check if utterance asks about this symptom
                if self._asks_about_symptom(trainee_utterance, symptom):
                    should_disclose = True
            else:
                # For general symptoms, disclose if trust is sufficient
                # and the question is open/relevant
                if classification.question_type.value in ["open", "clarifying"]:
                    # Probabilistic disclosure based on trust
                    if current_trust > symptom.requires_trust_level + 0.1:
                        should_disclose = True
            
            if should_disclose:
                symptom.disclosed = True
                self.state.clinical.disclosed_symptoms.add(symptom.name)
                newly_disclosed.append(symptom.name)
        
        return newly_disclosed
    
    def _asks_about_symptom(self, utterance: str, symptom: Symptom) -> bool:
        """Check if utterance specifically asks about a symptom"""
        utterance_lower = utterance.lower()
        
        # Check symptom name and description
        if symptom.name.lower().replace("_", " ") in utterance_lower:
            return True
        
        # Check layperson description keywords
        description_words = symptom.layperson_description.lower().split()
        key_words = [w for w in description_words if len(w) > 4]
        
        matches = sum(1 for w in key_words if w in utterance_lower)
        return matches >= 2 or (len(key_words) <= 2 and matches >= 1)
    
    def _build_context_string(self) -> str:
        """Build conversation context for classification"""
        if not self.state.conversation_history:
            return "Beginning of conversation"
        
        # Last 4 turns
        recent = self.state.conversation_history[-8:]
        context_parts = []
        
        for msg in recent:
            role = msg["role"].capitalize()
            context_parts.append(f"{role}: {msg['content']}")
        
        return "\n".join(context_parts)
    
    def get_opening_statement(self) -> str:
        """Get the patient's opening statement (chief complaint)"""
        if not self.case:
            return "I'm not feeling well."
        
        return self.case.chief_complaint
    
    def get_state_summary(self) -> dict:
        """Get current state for debugging/evaluation"""
        if not self.state:
            return {}
        return self.state.to_dict()
    
    def get_transcript(self) -> List[dict]:
        """Export conversation transcript"""
        if not self.state:
            return []
        return self.state.conversation_history
