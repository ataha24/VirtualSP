import pytest

from src.classifiers.classifier import (
    Appropriateness,
    EmpathyLevel,
    QuestionType,
    UtteranceClassification,
)
from src.engine.engine import DialogueEngine
from src.models.case import Case, PatientPersona, SymptomDefinition


@pytest.mark.asyncio
@pytest.mark.parametrize("case_id,target", [
    ("bell_palsy", "hyperacusis"),
    ("myasthenia_gravis", "dysphagia_fatigable"),
    ("multiple_sclerosis", "urinary_urgency"),
    ("brainstem_stroke", "facial_numbness_ipsilateral"),
    ("meningitis_bacterial", "petechial_rash"),
    ("seizure_new_onset", "prodrome"),
])
@pytest.mark.parametrize("trust,allowed", [(0.59, False), (0.60, True)])
async def test_direct_question_obeys_gate_before_generation(case_id, target, trust, allowed):
    from pathlib import Path
    from src.engine.generator import ResponseGenerator

    case = Case.from_json(Path(__file__).resolve().parents[1] / "data/cases" / f"{case_id}.json")
    definition = next(s for s in case.symptoms if s.name == target)
    definition.requires_trust = 0.60
    # Direct questions must work for either value of this flag.
    definition.requires_specific_question = False

    class Classifier(DummyClassifier):
        async def classify(self, **kwargs):
            assert target in kwargs["symptom_topics"]
            result = await super().classify(**kwargs)
            result.from_llm = True
            result.asked_about_symptoms = [target]
            return result

    class Generator(DummyGenerator):
        async def generate(self, **kwargs):
            self.calls += 1
            assert target in kwargs["newly_disclosed"]
            return definition.layperson_description, []

    generator = Generator()
    engine = DialogueEngine(Classifier(), generator, rag_enabled=False)
    engine.initialize_session(case)
    engine.state.interpersonal.trust = trust
    result = await engine.process_turn("Please tell me about this symptom.")
    assert generator.calls == int(allowed)
    assert (target in engine.state.clinical.disclosed_symptoms) == allowed
    if allowed:
        assert result.patient_response == definition.layperson_description
    else:
        assert result.patient_response == ResponseGenerator.WITHHELD_RESPONSE
        assert result.newly_disclosed == []
        assert result.guardrail_actions == [{"type": "closed_gate", "action": "gate_closed_response", "symptoms": [target]}]


@pytest.mark.asyncio
async def test_mixed_closed_question_does_not_mark_unspoken_facts_disclosed():
    from pathlib import Path
    case = Case.from_json(Path(__file__).resolve().parents[1] / "data/cases/bell_palsy.json")
    available = next(s for s in case.symptoms if s.name == "hyperacusis")
    available.requires_trust = 0.0
    withheld = next(s for s in case.symptoms if s.name != available.name)
    withheld.requires_trust = 1.0

    class Classifier(DummyClassifier):
        async def classify(self, **kwargs):
            result = await super().classify(**kwargs)
            result.from_llm = True
            result.asked_about_symptoms = [available.name, withheld.name]
            return result

    generator = DummyGenerator()
    engine = DialogueEngine(Classifier(), generator, rag_enabled=False)
    engine.initialize_session(case)
    result = await engine.process_turn("Can you tell me about both symptoms?")
    assert generator.calls == 0
    assert result.newly_disclosed == []
    assert available.name not in engine.state.clinical.disclosed_symptoms


class DummyClassifier:
    def reset(self):
        return None

    async def classify(self, trainee_utterance, patient_last_statement="", conversation_context="", symptom_topics=None, available_studies=None):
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
    ):
        self.calls += 1
        if self.calls == 1:
            return "It started gradually over hours and my face is droopy.", []
        return "I am not sure. It happened this morning.", [
            {"source": "Clinical reference", "content": "Sudden onset.", "relevance": 0.9}
        ]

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
    assert engine.state.conversation_history[-1]["rag_sources"] == result.rag_sources
    assert result.rag_sources[0]["source"] == "Clinical reference"
    assert any(item["action"] == "regenerate_once" for item in result.guardrail_actions)



def test_guardrail_ignores_everyday_words_shared_with_undisclosed_symptoms():
    case = Case(
        case_id="t2",
        diagnosis="Bell's palsy",
        localization="facial_nerve",
        chief_complaint="My face looks crooked",
        symptoms=[
            SymptomDefinition(
                name="facial_weakness_unilateral",
                layperson_description="The whole right side of my face is drooping, I can't move it",
                medical_term="facial weakness",
                onset="sudden this morning",
                severity=0.8,
                requires_trust=0.0,
                requires_specific_question=False,
            ),
            SymptomDefinition(
                name="hyperacusis",
                layperson_description="Sounds are really loud in my right ear, it's bothering me",
                medical_term="hyperacusis",
                onset="sudden this morning",
                severity=0.3,
                requires_trust=0.9,
                requires_specific_question=True,
            ),
        ],
        red_flags=[],
        persona=PatientPersona(name="Test", age=40, gender="female", occupation="x", initial_trust=0.5),
    )
    engine = DialogueEngine(classifier=DummyClassifier(), generator=DummyGenerator(), rag_enabled=False)
    engine.initialize_session(case)

    # Talking about the disclosed right-sided weakness is not a hyperacusis leak
    ordinary = "The right side of my face is drooping and I really can't move it."
    assert engine._detect_guardrail_violations(ordinary, ["facial_weakness_unilateral"]) == []

    # Describing the undisclosed symptom itself still is
    leak = "Sounds are so loud and it's bothering me."
    assert "undisclosed_symptom:hyperacusis" in engine._detect_guardrail_violations(
        leak, ["facial_weakness_unilateral"]
    )


@pytest.mark.asyncio
async def test_gated_symptom_unlocks_when_classifier_flags_question_in_other_words():
    class TopicClassifier(DummyClassifier):
        async def classify(self, trainee_utterance, patient_last_statement="", conversation_context="", symptom_topics=None, available_studies=None):
            assert "hyperacusis" in symptom_topics
            result = await super().classify(trainee_utterance)
            result.asked_about_symptoms = ["hyperacusis"]
            result.from_llm = True
            return result

    class PlainGenerator(DummyGenerator):
        async def generate(self, *args, **kwargs):
            return "Yeah, actually.", []

    case = Case(
        case_id="t3",
        diagnosis="Bell's palsy",
        localization="facial_nerve",
        chief_complaint="My face looks crooked",
        symptoms=[
            SymptomDefinition(
                name="hyperacusis",
                layperson_description="Sounds are really loud in my right ear, it's bothering me",
                medical_term="hyperacusis",
                onset="this morning",
                severity=0.3,
                requires_trust=0.4,
                requires_specific_question=True,
            ),
        ],
        red_flags=[],
        persona=PatientPersona(name="Test", age=40, gender="female", occupation="x", initial_trust=0.8),
    )
    engine = DialogueEngine(classifier=TopicClassifier(), generator=PlainGenerator(), rag_enabled=False)
    engine.initialize_session(case)

    # "hearing" shares no keywords with the description; only the classifier links them
    await engine.process_turn("Any changes in your hearing?")

    assert "hyperacusis" in engine.state.clinical.disclosed_symptoms


@pytest.mark.asyncio
async def test_empathy_phrase_does_not_unlock_symptom_sharing_its_words():
    class LLMClassifier(DummyClassifier):
        async def classify(self, trainee_utterance, patient_last_statement="", conversation_context="", symptom_topics=None, available_studies=None):
            result = await super().classify(trainee_utterance)
            result.from_llm = True  # the LLM saw no symptom question here
            return result

    class PlainGenerator(DummyGenerator):
        async def generate(self, *args, **kwargs):
            return "No, never.", []

    case = Case(
        case_id="t4",
        diagnosis="Bell's palsy",
        localization="facial_nerve",
        chief_complaint="My face looks crooked",
        symptoms=[
            SymptomDefinition(
                name="hyperacusis",
                layperson_description="Sounds are really loud in my right ear, it's bothering me",
                medical_term="hyperacusis",
                onset="this morning",
                severity=0.3,
                requires_trust=0.4,
                requires_specific_question=True,
            ),
        ],
        red_flags=[],
        persona=PatientPersona(name="Test", age=40, gender="female", occupation="x", initial_trust=0.8),
    )
    engine = DialogueEngine(classifier=LLMClassifier(), generator=PlainGenerator(), rag_enabled=False)
    engine.initialize_session(case)

    # Shares "sounds" and "really" with the description, but asks about nothing
    await engine.process_turn("That sounds really frightening. Has it happened before?")

    assert "hyperacusis" not in engine.state.clinical.disclosed_symptoms


@pytest.mark.asyncio
@pytest.mark.parametrize("utterance, expected", [
    ("I am not a doctor. I am a medical student", None),   # "ct" inside "doctor"
    ("Does it affect your vision? That's a fact?", None),
    ("Can we get a CT of the head?", "CT"),
    ("I'd like to order an MRI", "MRI"),
    ("Let's check some labs", "labs"),
])
async def test_imaging_requests_match_whole_words_only(utterance, expected):
    from src.classifiers.classifier import UtteranceClassifier
    result = await UtteranceClassifier(llm_client=None).classify(utterance)
    assert result.requested_imaging_type == expected
    assert result.is_imaging_request == (expected is not None)
