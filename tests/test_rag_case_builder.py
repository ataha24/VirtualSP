from src.rag.case_builder import RAGCaseBuilder


class DummyRetriever:
    def retrieve(self, query, top_k=None, context_filters=None):
        return []


def test_build_case_without_retrieval_hits():
    builder = RAGCaseBuilder(retriever=DummyRetriever())
    packet = builder.build_case(
        query="brainstem sudden vertigo and dysphagia",
        difficulty=7,
        persona_preset="anxious",
    )

    case = packet.case
    assert case.case_id.startswith("rag_")
    assert case.difficulty == 7
    assert len(case.symptoms) >= 4
    assert "RAG-generated neurology case" in case.diagnosis
    assert case.localization in ["brainstem", "general_neurology", "cerebellar", "left_mca", "spinal_cord"]

    chief = case.chief_complaint.lower()
    symptom_text = " ".join(s.layperson_description.lower() for s in case.symptoms)
    assert "spinning" in chief or "vertigo" in chief or "dizzy" in chief
    assert "swallow" in chief or "choking" in chief
    assert "spinning" in symptom_text or "vertigo" in symptom_text
    assert "swallow" in symptom_text or "choking" in symptom_text


def test_mca_prompt_generates_coherent_motor_language_pattern():
    builder = RAGCaseBuilder(retriever=DummyRetriever())
    packet = builder.build_case(
        query="left mca stroke with aphasia and right arm weakness",
        difficulty=8,
        persona_preset="guarded",
    )
    case = packet.case
    combined = " ".join(
        [case.chief_complaint.lower()] + [s.layperson_description.lower() for s in case.symptoms]
    )
    assert case.localization == "left_mca"
    assert "right arm" in combined or "right side" in combined
    assert "speech" in combined or "words" in combined or "aphasia" in combined
