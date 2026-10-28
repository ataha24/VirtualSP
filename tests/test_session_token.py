"""
Tests for stateless session tokens.

These cover the property the deployment depends on: encounter state can make a
round trip through the browser without the trainee being able to alter it.
"""

import pytest

from src.api.session_token import (
    InvalidSessionToken,
    apply_delta,
    restore_classifier,
    sign,
    state_to_delta,
    verify,
)
from src.models.state import create_initial_state


def make_state():
    return create_initial_state(
        diagnosis="left_mca_stroke",
        chief_complaint="My arm feels heavy",
        symptoms=[
            {"name": "arm_weakness", "description": "heavy arm", "onset": "6 hours ago",
             "severity": 0.8, "requires_trust": 0.2},
            {"name": "word_finding", "description": "words come out wrong", "onset": "6 hours ago",
             "severity": 0.6, "requires_trust": 0.6},
        ],
        red_flags=["sudden_onset"],
        initial_trust=0.5,
    )


def test_sign_verify_roundtrip():
    payload = {"case_id": "mca_stroke_left", "state": {"turn_count": 3}}
    assert verify(sign(payload)) == payload


def test_tampered_body_is_rejected():
    token = sign({"case_id": "x"})
    body, signature = token.split(".")
    with pytest.raises(InvalidSessionToken):
        verify(f"{body}x.{signature}")


def test_tampered_signature_is_rejected():
    token = sign({"case_id": "x"})
    body, _ = token.split(".")
    with pytest.raises(InvalidSessionToken):
        verify(f"{body}.AAAA")


@pytest.mark.parametrize("bad", ["", "nodot", "a.b.c", None])
def test_malformed_tokens_are_rejected(bad):
    with pytest.raises(InvalidSessionToken):
        verify(bad)


def test_state_delta_roundtrip_preserves_encounter():
    original = make_state()
    original.interpersonal.trust = 0.82
    original.interpersonal.frustration = 0.15
    original.interpersonal.rapport_established = True
    original.clinical.disclose_symptom("arm_weakness")
    original.clinical.disclose_study("ct_head")
    original.turn_count = 4
    original.conversation_history = [
        {"role": "trainee", "content": "What brings you in?"},
        {"role": "patient", "content": "My arm feels heavy.",
         "rag_sources": [{"source": "Clinical reference", "content": "Arm weakness.", "relevance": 0.9}]},
    ]

    delta = verify(sign(state_to_delta(original)))

    restored = make_state()
    apply_delta(restored, delta)

    assert restored.interpersonal.trust == pytest.approx(0.82)
    assert restored.interpersonal.frustration == pytest.approx(0.15)
    assert restored.interpersonal.rapport_established is True
    assert restored.clinical.disclosed_symptoms == {"arm_weakness"}
    assert restored.clinical.discovered_studies == {"ct_head"}
    assert restored.turn_count == 4
    assert len(restored.conversation_history) == 2
    assert restored.conversation_history == original.conversation_history

    # The per-symptom disclosed flag must be restored, not just the name set,
    # or an already-revealed symptom becomes disclosable a second time.
    disclosed = {s.name: s.disclosed for s in restored.clinical.symptom_timeline}
    assert disclosed == {"arm_weakness": True, "word_finding": False}
    assert [s.name for s in restored.clinical.get_undisclosed_symptoms()] == ["word_finding"]


def test_apply_delta_clamps_out_of_range_values():
    """Even a validly signed payload should not push state outside 0..1."""
    state = make_state()
    apply_delta(state, {"interpersonal": {"trust": 5.0, "frustration": -2.0}})
    assert state.interpersonal.trust == 1.0
    assert state.interpersonal.frustration == 0.0


def test_restore_classifier_rebuilds_question_memory():
    class FakeClassifier:
        _previous_questions = None

    state = make_state()
    state.conversation_history = [
        {"role": "trainee", "content": "Where does it hurt?"},
        {"role": "patient", "content": "My arm."},
        {"role": "trainee", "content": "When did it start?"},
        {"role": "patient", "content": "This morning."},
    ]

    classifier = FakeClassifier()
    restore_classifier(classifier, state)

    assert classifier._previous_questions == ["Where does it hurt?", "When did it start?"]
