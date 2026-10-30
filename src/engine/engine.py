"""
Dialogue Engine

The core state machine that processes each turn.
This is where the magic happens - deterministic, auditable state updates.
"""

import re
from typing import Optional, List, Dict
from dataclasses import dataclass, field

from ..models.state import PatientState, Symptom
from ..models.case import Case
from ..study_requests import matching_studies, unspecified_request
from ..classifiers.classifier import UtteranceClassifier, UtteranceClassification
from .generator import ResponseGenerator
from ..rag.schemas import RetrievedKnowledge
from ..rag.retriever import HybridRetriever

# Everyday words that appear in many layperson symptom descriptions. Counting
# them as symptom keywords made ordinary replies ("my right side... I can't")
# look like leaks of unrelated undisclosed symptoms.
GUARDRAIL_IGNORED_WORDS = {
    "right", "really", "can't", "couldn't", "don't", "there", "about", "whole",
    "little", "thing", "things", "something", "since", "after", "before",
    "still", "every", "always", "never", "other", "which", "would", "could",
    "think", "pretty", "sometimes", "that's", "feels", "feeling",
}


@dataclass
class TurnResult:
    """Result of processing a single turn"""
    patient_response: str
    classification: UtteranceClassification
    state_changes: dict
    newly_disclosed: List[str]
    emotional_event: Optional[str] = None  # e.g., "escalation", "rapport_established"
    retrieval_used: bool = False
    retrieved_sources: List[dict] = field(default_factory=list)
    guardrail_actions: List[dict] = field(default_factory=list)
    discovered_study: Optional[str] = None  # Name of a lab/imaging study unlocked this turn
    discovered_studies: List[str] = field(default_factory=list)
    unspecified_study_request: Optional[str] = None  # "labs"/"imaging" asked for without naming a test
    rag_sources: Optional[List[dict]] = None  # RAG chunks used during generation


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
        retriever: Optional[HybridRetriever] = None,
        rag_enabled: bool = True,
    ):
        self.classifier = classifier
        self.generator = generator
        self.retriever = retriever
        self.rag_enabled = rag_enabled
        self.state: Optional[PatientState] = None
        self.case: Optional[Case] = None
        self.session_knowledge_packet: List[RetrievedKnowledge] = []
        self.session_difficulty: Optional[int] = None
    
    def initialize_session(self, case: Case, difficulty_override: Optional[int] = None) -> PatientState:
        """
        Initialize a new session from a case definition.
        Returns the initial patient state.
        """
        self.case = case
        self.session_difficulty = difficulty_override
        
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
        self.session_knowledge_packet = self._retrieve_case_knowledge_packet()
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
            symptom_topics={
                s.name: s.layperson_description
                for s in self.state.clinical.get_undisclosed_symptoms()
            },
            available_studies={
                category: [study["name"] for study in self.case.available_studies.get(category, [])]
                for category in ("labs", "imaging")
            },
        )
        
        # Step 2: Update state based on classification
        state_changes = self._update_state(classification)
        
        # Step 3: Check for emotional events
        emotional_event = self._check_emotional_events()
        
        # Step 4: Determine disclosable symptoms
        newly_disclosed = self._process_disclosure(trainee_utterance, classification)
        
        turn_knowledge = self._retrieve_turn_context_packet(
            trainee_utterance=trainee_utterance,
            classification=classification,
        )
        knowledge_context = self.session_knowledge_packet + turn_knowledge

        # A closed fact must not reach free-form generation when it is asked
        # about directly. Permission is checked after this turn's state update,
        # so a question that legitimately unlocks the fact still gets generated.
        guardrail_actions: List[dict] = []
        withheld_asked = [s.name for s in self.state.clinical.get_undisclosed_symptoms()
                          if (s.name in classification.asked_about_symptoms if classification.from_llm
                              else self._asks_about_symptom(trainee_utterance, s))]
        if withheld_asked:
            response, rag_sources = ResponseGenerator.WITHHELD_RESPONSE, []
            guardrail_actions.append({"type": "closed_gate", "action": "gate_closed_response",
                                      "symptoms": withheld_asked})
            # A mixed question is declined as a whole. Do not record other
            # newly permitted facts as disclosed when none were spoken.
            for symptom in self.state.clinical.symptom_timeline:
                if symptom.name in newly_disclosed:
                    symptom.disclosed = False
                    self.state.clinical.disclosed_symptoms.discard(symptom.name)
            newly_disclosed = []
        else:
            # Step 5: Generate constrained response
            response, rag_sources = await self.generator.generate(
                state=self.state,
                trainee_utterance=trainee_utterance,
                classification=classification,
                newly_disclosed=newly_disclosed,
                emotional_event=emotional_event,
                case=self.case,
            )
            # Step 6: Guardrail check and one-shot regeneration when needed
            violations = self._detect_guardrail_violations(response=response, newly_disclosed=newly_disclosed)
            if violations:
                guardrail_actions.append({"type": "validation_failure", "action": "regenerate_once"})
                response, rag_sources = await self.generator.generate(
                    state=self.state,
                    trainee_utterance=trainee_utterance,
                    classification=classification,
                    newly_disclosed=newly_disclosed,
                    emotional_event=emotional_event,
                    case=self.case,
                )
                violations = self._detect_guardrail_violations(response=response, newly_disclosed=newly_disclosed)
                if violations:
                    guardrail_actions.append({"type": "validation_failure", "action": "fallback_safe_response"})
                    response = self.generator._generate_fallback(
                        state=self.state,
                        newly_disclosed=newly_disclosed,
                        emotional_event_type=emotional_event,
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
            "rag_sources": rag_sources or [],
        })
        self.state.turn_count += 1
        
        # The LLM classifier judges which case studies were ordered; without it,
        # match named tests. A generic request names no test and orders nothing.
        if classification.requested_studies is not None:
            requested_studies = classification.requested_studies
            unspecified = classification.unspecified_study_request
        else:
            requested_studies = matching_studies(trainee_utterance, self.case.available_studies)
            unspecified = unspecified_request(trainee_utterance)
        discovered_studies = [name for name in requested_studies
                              if name not in self.state.clinical.discovered_studies]
        for name in discovered_studies:
            self.state.clinical.disclose_study(name)

        return TurnResult(
            patient_response=response,
            classification=classification,
            state_changes=state_changes,
            newly_disclosed=newly_disclosed,
            emotional_event=emotional_event,
            retrieval_used=bool(knowledge_context),
            retrieved_sources=self._serialize_sources(knowledge_context),
            guardrail_actions=guardrail_actions,
            discovered_study=discovered_studies[0] if discovered_studies else None,
            discovered_studies=discovered_studies,
            unspecified_study_request=unspecified,
            rag_sources=rag_sources,
        )

    def _serialize_sources(self, hits: List[RetrievedKnowledge]) -> List[dict]:
        dedup: Dict[str, dict] = {}
        for hit in hits:
            dedup[hit.chunk_id] = {
                "chunk_id": hit.chunk_id,
                "source_file": hit.source_file,
                "page": hit.page,
                "score": round(hit.score, 4),
            }
        return list(dedup.values())

    def _retrieve_case_knowledge_packet(self) -> List[RetrievedKnowledge]:
        if not self.rag_enabled or not self.retriever or not self.case:
            return []
        query = f"{self.case.diagnosis}. {self.case.localization}. {self.case.chief_complaint}"
        filters = {
            "localization": self.case.localization,
            "diagnosis_family": self._diagnosis_family(self.case.diagnosis),
            "difficulty": self.session_difficulty if self.session_difficulty is not None else self.case.difficulty,
            "intent": "initial_case_packet",
        }
        return self.retriever.retrieve(query=query, context_filters=filters)

    def _retrieve_turn_context_packet(
        self,
        trainee_utterance: str,
        classification: UtteranceClassification,
    ) -> List[RetrievedKnowledge]:
        if not self.rag_enabled or not self.retriever or not self.case:
            return []
        intent = "timeline" if any(x in trainee_utterance.lower() for x in ["when", "start", "onset", "timeline"]) else "general"
        query = f"{trainee_utterance} | diagnosis: {self.case.diagnosis} | disclosure: {self.state.interpersonal.get_disclosure_level().value}"
        filters = {
            "localization": self.case.localization,
            "diagnosis_family": self._diagnosis_family(self.case.diagnosis),
            "difficulty": self.session_difficulty if self.session_difficulty is not None else self.case.difficulty,
            "intent": intent,
        }
        top_k = 2 if classification.question_type.value == "closed" else 4
        return self.retriever.retrieve(query=query, top_k=top_k, context_filters=filters)

    def _diagnosis_family(self, diagnosis: str) -> str:
        lowered = diagnosis.lower()
        if lowered.startswith("rag-generated neurology case:"):
            lowered = lowered.split(":", 1)[1].strip()
        if "stroke" in lowered or "ischemi" in lowered or "tia" in lowered:
            return "stroke"
        if "brainstem" in lowered or "posterior circulation" in lowered:
            return "stroke"
        if "migraine" in lowered:
            return "migraine"
        if "multiple sclerosis" in lowered:
            return "multiple sclerosis"
        return lowered.split()[0] if lowered else "neurology"

    def _detect_guardrail_violations(self, response: str, newly_disclosed: List[str]) -> List[str]:
        violations: List[str] = []
        response_lower = response.lower()
        allowed = set(self.state.clinical.disclosed_symptoms) | set(newly_disclosed)

        # Detect prompt leakage/meta-instruction leakage from weaker local models.
        leakage_markers = [
            "patient profile",
            "current state",
            "what you can disclose",
            "behavioral constraints",
            "external_knowledge_context",
            "trainee just said",
            "respond only with",
        ]
        if any(marker in response_lower for marker in leakage_markers):
            violations.append("prompt_leakage")

        # Check symptom leakage against case truth.
        for symptom in self.state.clinical.symptom_timeline:
            if symptom.name in allowed:
                continue
            keywords = [
                w for w in re.findall(r"[a-z']+", symptom.layperson_description.lower())
                if len(w) > 4 and w not in GUARDRAIL_IGNORED_WORDS
            ]
            if not keywords:
                continue
            matches = sum(1 for word in keywords if word in response_lower)
            if matches >= 2:
                violations.append(f"undisclosed_symptom:{symptom.name}")

        # Basic timeline contradiction checks for common sudden/gradual mismatch.
        onset_markers = " ".join(s.onset.lower() for s in self.state.clinical.symptom_timeline)
        case_sudden = "sudden" in onset_markers
        case_gradual = "gradual" in onset_markers
        response_sudden = "sudden" in response_lower or "all at once" in response_lower
        response_gradual = "gradual" in response_lower or "over hours" in response_lower or "slowly" in response_lower
        if case_sudden and response_gradual:
            violations.append("timeline_contradiction:gradual")
        if case_gradual and response_sudden:
            violations.append("timeline_contradiction:sudden")

        return violations
    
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
            asked = (symptom.name in classification.asked_about_symptoms if classification.from_llm
                     else self._asks_about_symptom(trainee_utterance, symptom))
            # A specific question can unlock any symptom whose trust gate is
            # open. requires_specific_question prevents unsolicited disclosure;
            # it does not prohibit direct questions for general symptoms.
            if asked:
                should_disclose = True
            
            # Symptoms requiring specific questions
            elif symptom.requires_specific_question:
                should_disclose = False
            else:
                # For general symptoms, disclose if trust is sufficient
                # and the question is open/relevant
                if classification.question_type.value in ["open", "clarifying"]:
                    # Additional trust margin for unsolicited elaboration.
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
        description_words = re.findall(r"[a-z']+", symptom.layperson_description.lower())
        key_words = [w for w in description_words if len(w) > 4 and w not in GUARDRAIL_IGNORED_WORDS]
        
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

    def _get_physical_finding_images(self) -> List[dict]:
        """
        Backward-compatibility shim for UI/debug paths that request physical finding images.

        Some deployments include optional media attachment hooks; when unavailable, we
        return an empty list so core dialogue flow remains functional.
        """
        return []
