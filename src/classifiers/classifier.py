"""
Utterance Classifier

Classifies trainee utterances to determine how they affect patient state.
This is the behavioral input layer.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional
import os
import json
import re

from ..hosted_llm import LLMRateLimitedError, create_chat_completion


class QuestionType(Enum):
    """How the question is structured"""
    OPEN = "open"               # "Tell me about your symptoms"
    CLOSED = "closed"           # "Is the pain sharp?"
    LEADING = "leading"         # "You don't have chest pain, do you?"
    INTERRUPTING = "interrupting"  # Cut off patient mid-sentence
    CLARIFYING = "clarifying"   # "When you say 'heavy', what do you mean?"


class EmpathyLevel(Enum):
    """Emotional quality of the utterance"""
    EMPATHIC = "empathic"       # Acknowledges feelings, validates
    NEUTRAL = "neutral"         # Neither warm nor cold
    DISMISSIVE = "dismissive"   # Ignores or minimizes concerns


class Appropriateness(Enum):
    """Clinical appropriateness of the question"""
    APPROPRIATE = "appropriate"     # Relevant to current clinical picture
    PREMATURE = "premature"         # Asking about things not yet indicated
    OFF_TOPIC = "off_topic"         # Irrelevant to clinical situation
    EXCELLENT = "excellent"         # Particularly well-timed/targeted


@dataclass
class UtteranceClassification:
    """Complete classification of a trainee utterance"""
    question_type: QuestionType
    empathy_level: EmpathyLevel
    appropriateness: Appropriateness
    
    # Additional signals
    interrupts_patient: bool = False
    uses_jargon: bool = False           # Medical jargon patient won't understand
    asks_sensitive_topic: bool = False  # Touches on stigma/social issues
    repeats_question: bool = False      # Already asked this
    
    # Imaging requests
    is_imaging_request: bool = False
    requested_imaging_type: Optional[str] = None

    # Gated symptoms this utterance specifically asks about, in any wording
    asked_about_symptoms: List[str] = field(default_factory=list)
    # True when an LLM produced this classification (and so asked_about_symptoms)
    from_llm: bool = False
    
    # Confidence in classification
    confidence: float = 0.8
    reasoning: str = ""
    
    def get_trust_delta(self) -> float:
        """Calculate impact on trust from this utterance"""
        delta = 0.0
        
        # Question type impacts
        if self.question_type == QuestionType.OPEN:
            delta += 0.05
        elif self.question_type == QuestionType.LEADING:
            delta -= 0.1
        elif self.question_type == QuestionType.INTERRUPTING:
            delta -= 0.15
        elif self.question_type == QuestionType.CLARIFYING:
            delta += 0.03
        
        # Empathy impacts
        if self.empathy_level == EmpathyLevel.EMPATHIC:
            delta += 0.08
        elif self.empathy_level == EmpathyLevel.DISMISSIVE:
            delta -= 0.15
        
        # Appropriateness impacts
        if self.appropriateness == Appropriateness.EXCELLENT:
            delta += 0.05
        elif self.appropriateness == Appropriateness.OFF_TOPIC:
            delta -= 0.05
        
        # Modifiers
        if self.interrupts_patient:
            delta -= 0.1
        if self.uses_jargon:
            delta -= 0.05
        if self.repeats_question:
            delta -= 0.03
        
        return delta
    
    def get_frustration_delta(self) -> float:
        """Calculate impact on patient frustration"""
        delta = 0.0
        
        if self.question_type == QuestionType.INTERRUPTING:
            delta += 0.15
        if self.question_type == QuestionType.LEADING:
            delta += 0.05
        
        if self.empathy_level == EmpathyLevel.DISMISSIVE:
            delta += 0.12
        elif self.empathy_level == EmpathyLevel.EMPATHIC:
            delta -= 0.05
        
        if self.repeats_question:
            delta += 0.08
        if self.uses_jargon:
            delta += 0.03
        
        return delta
    
    def to_dict(self) -> dict:
        return {
            "question_type": self.question_type.value,
            "empathy_level": self.empathy_level.value,
            "appropriateness": self.appropriateness.value,
            "interrupts_patient": self.interrupts_patient,
            "uses_jargon": self.uses_jargon,
            "repeats_question": self.repeats_question,
            "trust_delta": self.get_trust_delta(),
            "frustration_delta": self.get_frustration_delta(),
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "is_imaging_request": self.is_imaging_request,
            "requested_imaging_type": self.requested_imaging_type,
            "asked_about_symptoms": self.asked_about_symptoms,
        }


class UtteranceClassifier:
    """
    Classifies trainee utterances using LLM with structured output.
    
    This is critical infrastructure - we use the LLM for classification,
    but the CONSEQUENCES are deterministic based on the classification.
    """
    
    CLASSIFICATION_PROMPT = """You are analyzing a medical trainee's utterance to a standardized patient.
Classify the utterance along these dimensions:

1. QUESTION_TYPE: 
   - "open": Patient can answer in their own words (e.g., "Tell me about your symptoms")
   - "closed": Yes/no or short answer (e.g., "Is the pain sharp?")
   - "leading": Suggests the answer (e.g., "You don't have chest pain, do you?")
   - "interrupting": Cuts off or doesn't let patient finish
   - "clarifying": Asks for more detail about something patient said

2. EMPATHY_LEVEL:
   - "empathic": Acknowledges feelings, validates concerns
   - "neutral": Neither warm nor cold
   - "dismissive": Ignores or minimizes patient's concerns

3. APPROPRIATENESS (given the clinical context):
   - "excellent": Particularly well-targeted question
   - "appropriate": Relevant to the clinical picture
   - "premature": Asking about things not yet indicated
   - "off_topic": Not relevant to the clinical situation

Also identify:
- interrupts_patient: true if cutting off patient
- uses_jargon: true if using medical terms patient might not understand
- asks_sensitive_topic: true if touching on stigma or social issues

Introducing themselves, or correcting a misunderstanding (for example "I'm a student, not a
doctor"), is ordinary conversation: neutral or better, not dismissive, interrupting, or off topic.
- asks_about: ids from the symptom list below that the utterance specifically asks about, in any
  wording (e.g. "any changes in your hearing?" asks about a symptom involving sounds). A general
  question like "anything else?" asks about none of them. Use [] if none apply.

Symptoms the patient has not mentioned yet (id: patient's description):
{symptom_topics}

Conversation context:
{context}

Patient's last statement:
{patient_last_statement}

Trainee's utterance to classify:
{trainee_utterance}

Respond in JSON format:
{{
    "question_type": "open|closed|leading|interrupting|clarifying",
    "empathy_level": "empathic|neutral|dismissive",
    "appropriateness": "excellent|appropriate|premature|off_topic",
    "interrupts_patient": true|false,
    "uses_jargon": true|false,
    "asks_sensitive_topic": true|false,
    "asks_about": ["symptom_id", ...],
    "reasoning": "brief explanation"
}}"""

    def __init__(self, llm_client=None, provider: str = "openai", model: str = None):
        self.llm_client = llm_client
        self.provider = provider
        self.model = model
        self._previous_questions: list[str] = []
    
    async def classify(
        self,
        trainee_utterance: str,
        patient_last_statement: str = "",
        conversation_context: str = "",
        symptom_topics: Optional[Dict[str, str]] = None,
    ) -> UtteranceClassification:
        """
        Classify a trainee utterance.

        symptom_topics maps not-yet-disclosed symptom ids to their layperson
        descriptions, so the LLM can recognise questions about them however
        they are worded.
        
        Returns structured classification used by state update engine.
        """
        # Check for repeated questions
        is_repeat = any(
            self._is_similar_question(trainee_utterance, prev)
            for prev in self._previous_questions[-5:]
        )
        self._previous_questions.append(trainee_utterance)
        
        # Get LLM classification
        if self.llm_client:
            classification = await self._classify_with_llm(
                trainee_utterance,
                patient_last_statement,
                conversation_context,
                symptom_topics or {},
            )
        else:
            # Fallback to heuristic classification
            classification = self._classify_heuristic(trainee_utterance)
        
        classification.repeats_question = is_repeat
        
        # Heuristic fallbacks for common imaging terms
        utterance_lower = trainee_utterance.lower()

        # Whole words only: a substring test matched "ct" inside "doctor"
        def mentions(term: str) -> bool:
            return re.search(rf"\b{re.escape(term)}s?\b", utterance_lower) is not None

        imaging_terms = ["mri", "ct", "imaging", "scan", "labs", "blood work", "cbc", "bmp", "glucose"]
        if any(mentions(term) for term in imaging_terms):
            classification.is_imaging_request = True
            for term in ["mri", "ct", "cbc", "bmp"]:
                if mentions(term):
                    classification.requested_imaging_type = term.upper()
                    break
            
            # Generic fallback if no specific test found
            if not classification.requested_imaging_type:
                if mentions("labs") or mentions("blood work"):
                    classification.requested_imaging_type = "labs"
                elif mentions("imaging") or mentions("scan"):
                    classification.requested_imaging_type = "imaging"
        
        return classification
    
    async def _classify_with_llm(
        self,
        trainee_utterance: str,
        patient_last_statement: str,
        conversation_context: str,
        symptom_topics: Dict[str, str],
    ) -> UtteranceClassification:
        """Use LLM for classification with structured output"""
        prompt = self.CLASSIFICATION_PROMPT.format(
            context=conversation_context,
            patient_last_statement=patient_last_statement,
            trainee_utterance=trainee_utterance,
            symptom_topics="\n".join(f"- {k}: {v}" for k, v in symptom_topics.items()) or "(none)",
        )
        
        try:
            if self.provider in ["ollama", "huggingface"]:
                response = await self.llm_client.chat_completions_create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1,
                    format="json",
                )
                content = response["message"]["content"]
                # Extract JSON from response (handle potential markdown wrapping)
                result = self._parse_json(content)
            elif self.provider in ["openai", "llama_cpp"]:
                model_name = self.model or ("gpt-4-turbo-preview" if self.provider == "openai" else "tinyllama")
                # The reply is a few labels; the cap leaves room for low-effort reasoning
                response = await create_chat_completion(
                    self.llm_client,
                    model=model_name,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1,
                    max_tokens=1024,
                )
                content = response.choices[0].message.content
                # OpenAI-compatible local servers may wrap JSON in markdown or text.
                result = self._parse_json(content or "")
            else:  # anthropic
                response = await self.llm_client.messages.create(
                    model=self.model or "claude-sonnet-5-5",
                    max_tokens=500,
                    messages=[{"role": "user", "content": prompt}],
                )
                result = self._parse_json(response.content[0].text)
            
            return UtteranceClassification(
                question_type=QuestionType(result.get("question_type", "closed")),
                empathy_level=EmpathyLevel(result.get("empathy_level", "neutral")),
                appropriateness=Appropriateness(result.get("appropriateness", "appropriate")),
                interrupts_patient=result.get("interrupts_patient", False),
                uses_jargon=result.get("uses_jargon", False),
                asks_sensitive_topic=result.get("asks_sensitive_topic", False),
                confidence=0.85,
                reasoning=result.get("reasoning", ""),
                asked_about_symptoms=[s for s in result.get("asks_about") or [] if s in symptom_topics],
                from_llm=True,
            )
        except LLMRateLimitedError:
            # Don't quietly fall back to heuristics: the turn should wait instead
            raise
        except Exception as e:
            print(f"Classification error: {e}")
            # Fallback on error
            return self._classify_heuristic(trainee_utterance)
    
    @staticmethod
    def _parse_json(content: str) -> dict:
        """Parse the outermost JSON object, tolerating markdown fences or prose around it."""
        start, end = content.find("{"), content.rfind("}")
        if start != -1 and end > start:
            return json.loads(content[start:end + 1])
        return json.loads(content)

    def _classify_heuristic(self, utterance: str) -> UtteranceClassification:
        """Simple rule-based classification as fallback"""
        utterance_lower = utterance.lower().strip()
        
        # Question type heuristics
        if utterance_lower.startswith(("tell me", "describe", "what", "how")):
            question_type = QuestionType.OPEN
        elif ", right?" in utterance_lower or ", do you?" in utterance_lower:
            question_type = QuestionType.LEADING
        elif "you mean" in utterance_lower or "clarify" in utterance_lower:
            question_type = QuestionType.CLARIFYING
        else:
            question_type = QuestionType.CLOSED
        
        # Empathy heuristics
        empathic_phrases = ["understand", "sounds", "must be", "sorry to hear", "that's difficult"]
        dismissive_phrases = ["just", "only", "really?", "are you sure", "but"]
        
        if any(phrase in utterance_lower for phrase in empathic_phrases):
            empathy = EmpathyLevel.EMPATHIC
        elif any(phrase in utterance_lower for phrase in dismissive_phrases):
            empathy = EmpathyLevel.DISMISSIVE
        else:
            empathy = EmpathyLevel.NEUTRAL
        
        # Jargon detection (simplified)
        jargon_terms = ["infarct", "ischemia", "hemorrhage", "paresthesia", "hemiparesis", 
                       "diplopia", "ataxia", "aphasia", "dysarthria", "vertigo"]
        uses_jargon = any(term in utterance_lower for term in jargon_terms)
        
        return UtteranceClassification(
            question_type=question_type,
            empathy_level=empathy,
            appropriateness=Appropriateness.APPROPRIATE,  # Hard to detect without context
            uses_jargon=uses_jargon,
            confidence=0.6,
            reasoning="Heuristic classification",
        )
    
    def _is_similar_question(self, q1: str, q2: str) -> bool:
        """Check if two questions are essentially the same"""
        # Simple overlap check - could use embeddings for better matching
        words1 = set(q1.lower().split())
        words2 = set(q2.lower().split())
        
        if not words1 or not words2:
            return False
        
        overlap = len(words1 & words2) / min(len(words1), len(words2))
        return overlap > 0.7
    
    def reset(self):
        """Reset for new conversation"""
        self._previous_questions = []
