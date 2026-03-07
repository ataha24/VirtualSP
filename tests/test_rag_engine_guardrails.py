import pytest

from src.classifiers.classifier import (
    Appropriateness,
    EmpathyLevel,
    QuestionType,
    UtteranceClassification,
)
from src.engine.engine import DialogueEngine
from src.models.case import Case, PatientPersona, SymptomDefinition


class DummyClassifier:
    def reset(self):
        return None

    async def classify(self, trainee_utterance, patient_last_statement="", conversation_context=""):
        return UtteranceClassification(
            question_type=QuestionType.CLOSED,
            empathy_level=EmpathyLevel.NEUTRAL,
            appropriateness=Appropriateness.APPROPRIATE,
        )


class DummyGenerator:
    def __init__(self):
        self.calls = 0

    async def generate(
        self,
        state,
        trainee_utterance,
        classification,
        newly_disclosed,
        emotional_event,
        case,
        external_knowledge_context=None,
        guardrail_instruction=None,
    ):
        self.calls += 1
        if self.calls == 1:
            return "It started gradually over hours and my face is droopy."
        return "I am not sure. It happened this morning."

    def _generate_fallback(self, state, newly_disclosed, emotional_event_type):
        return "I don't want to talk about that."


class DummyRetriever:
    def retrieve(self, query, top_k=None, context_filters=None):
        return []


@pytest.mark.asyncio
async def test_guardrail_regenerates_when_response_leaks_undisclosed_or_wrong_timeline():
    case = Case(
        case_id="t1",
        diagnosis="Left MCA territory ischemic stroke",
        localization="left_mca",
        chief_complaint="My arm feels weak",
        symptoms=[
            SymptomDefinition(
                name="right_arm_weakness",
                layperson_description="My right arm feels weak",
                medical_term="right hemiparesis",
                onset="sudden 2 hours ago",
                severity=0.8,
                requires_trust=0.2,
                requires_specific_question=False,
            ),
            SymptomDefinition(
                name="right_facial_droop",
                layperson_description="My face is droopy on the right side",
                medical_term="facial droop",
                onset="sudden 2 hours ago",
                severity=0.4,
                requires_trust=0.9,
                requires_specific_question=True,
            ),
        ],
        red_flags=["sudden_onset"],
        persona=PatientPersona(name="Test", age=60, gender="male", occupation="x", initial_trust=0.4),
    )

    engine = DialogueEngine(
        classifier=DummyClassifier(),
        generator=DummyGenerator(),
        retriever=DummyRetriever(),
        rag_enabled=True,
    )
    engine.initialize_session(case)
    result = await engine.process_turn("When did this start?")

    assert result.patient_response == "I am not sure. It happened this morning."
    assert any(item["action"] == "regenerate_once" for item in result.guardrail_actions)

