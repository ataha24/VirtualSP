"""
Unit Tests for Patient State and Dialogue Engine
"""

import pytest
from src.models.state import (
    PatientState, ClinicalState, InterpersonalState, SocialContext, 
    Symptom, DisclosureLevel, create_initial_state
)
from src.classifiers.classifier import (
    UtteranceClassifier, UtteranceClassification, 
    QuestionType, EmpathyLevel, Appropriateness
)


class TestPatientState:
    """Tests for patient state management"""
    
    def test_initial_state_creation(self):
        """Test creating initial patient state"""
        state = create_initial_state(
            diagnosis="mca_stroke",
            chief_complaint="My arm feels weak",
            symptoms=[
                {"name": "arm_weakness", "description": "right arm weakness", "onset": "6h ago", "severity": 0.8},
                {"name": "facial_droop", "description": "face drooping", "onset": "6h ago", "severity": 0.5},
            ],
            red_flags=["sudden_onset"],
            initial_trust=0.6,
        )
        
        assert state.clinical.diagnosis == "mca_stroke"
        assert state.interpersonal.trust == 0.6
        assert len(state.clinical.symptom_timeline) == 2
    
    def test_disclosure_level_transitions(self):
        """Test that disclosure level changes with trust"""
        interpersonal = InterpersonalState(trust=0.8)
        assert interpersonal.get_disclosure_level() == DisclosureLevel.FULL
        
        interpersonal.trust = 0.5
        assert interpersonal.get_disclosure_level() == DisclosureLevel.PARTIAL
        
        interpersonal.trust = 0.25
        assert interpersonal.get_disclosure_level() == DisclosureLevel.MINIMAL
        
        interpersonal.trust = 0.1
        assert interpersonal.get_disclosure_level() == DisclosureLevel.REFUSING
    
    def test_symptom_disclosure_gating(self):
        """Test that symptoms are gated by trust level"""
        state = create_initial_state(
            diagnosis="test",
            chief_complaint="test",
            symptoms=[
                {"name": "easy_symptom", "requires_trust": 0.2},
                {"name": "hard_symptom", "requires_trust": 0.7},
            ],
            red_flags=[],
            initial_trust=0.5,
        )
        
        disclosable = state.clinical.get_disclosable_symptoms(trust_level=0.5)
        names = [s.name for s in disclosable]
        
        assert "easy_symptom" in names
        assert "hard_symptom" not in names
    
    def test_state_clamping(self):
        """Test that interpersonal values stay in valid range"""
        interpersonal = InterpersonalState(trust=0.5)
        interpersonal.trust -= 1.0  # Should clamp to 0
        interpersonal.frustration += 2.0  # Should clamp to 1
        interpersonal.clamp()
        
        assert interpersonal.trust == 0.0
        assert interpersonal.frustration == 1.0
    
    def test_emotional_escalation_trigger(self):
        """Test escalation detection"""
        interpersonal = InterpersonalState(
            frustration=0.7,
            emotional_volatility=0.5,
        )
        
        assert interpersonal.should_escalate() is True
        
        # Once escalated, shouldn't trigger again
        interpersonal.emotional_escalation = True
        assert interpersonal.should_escalate() is False


class TestUtteranceClassification:
    """Tests for utterance classification"""
    
    def test_trust_delta_calculation(self):
        """Test trust impact calculation"""
        # Open + empathic = positive
        classification = UtteranceClassification(
            question_type=QuestionType.OPEN,
            empathy_level=EmpathyLevel.EMPATHIC,
            appropriateness=Appropriateness.APPROPRIATE,
        )
        assert classification.get_trust_delta() > 0
        
        # Leading + dismissive = negative
        classification = UtteranceClassification(
            question_type=QuestionType.LEADING,
            empathy_level=EmpathyLevel.DISMISSIVE,
            appropriateness=Appropriateness.APPROPRIATE,
        )
        assert classification.get_trust_delta() < 0
    
    def test_frustration_delta_calculation(self):
        """Test frustration impact calculation"""
        # Interrupting = frustration increase
        classification = UtteranceClassification(
            question_type=QuestionType.INTERRUPTING,
            empathy_level=EmpathyLevel.NEUTRAL,
            appropriateness=Appropriateness.APPROPRIATE,
        )
        assert classification.get_frustration_delta() > 0
        
        # Empathic = frustration decrease
        classification = UtteranceClassification(
            question_type=QuestionType.OPEN,
            empathy_level=EmpathyLevel.EMPATHIC,
            appropriateness=Appropriateness.APPROPRIATE,
        )
        assert classification.get_frustration_delta() < 0
    
    def test_heuristic_classification(self):
        """Test fallback heuristic classification"""
        classifier = UtteranceClassifier(llm_client=None)
        
        # Open question
        result = classifier._classify_heuristic("Tell me about your symptoms")
        assert result.question_type == QuestionType.OPEN
        
        # Leading question
        result = classifier._classify_heuristic("You don't have chest pain, do you?")
        assert result.question_type == QuestionType.LEADING
    
    def test_repeat_question_detection(self):
        """Test detection of repeated questions"""
        classifier = UtteranceClassifier(llm_client=None)
        
        # Add a question to history
        classifier._previous_questions = ["When did the pain start?"]
        
        # Similar question should be detected as repeat
        assert classifier._is_similar_question(
            "When did your pain start?",
            "When did the pain start?"
        ) is True


class TestStateUpdateLogic:
    """Tests for state update determinism"""
    
    def test_trust_accumulates(self):
        """Test that trust changes accumulate over multiple turns"""
        state = create_initial_state(
            diagnosis="test",
            chief_complaint="test",
            symptoms=[],
            red_flags=[],
            initial_trust=0.5,
        )
        
        # Simulate positive interaction
        classification = UtteranceClassification(
            question_type=QuestionType.OPEN,
            empathy_level=EmpathyLevel.EMPATHIC,
            appropriateness=Appropriateness.EXCELLENT,
        )
        
        initial_trust = state.interpersonal.trust
        delta = classification.get_trust_delta()
        state.interpersonal.trust += delta
        state.interpersonal.clamp()
        
        assert state.interpersonal.trust > initial_trust
    
    def test_negative_interaction_sequence(self):
        """Test that sustained poor technique degrades relationship"""
        state = create_initial_state(
            diagnosis="test",
            chief_complaint="test",
            symptoms=[],
            red_flags=[],
            initial_trust=0.7,
        )
        state.interpersonal.emotional_volatility = 0.5
        
        # Simulate multiple dismissive interactions
        for _ in range(5):
            classification = UtteranceClassification(
                question_type=QuestionType.LEADING,
                empathy_level=EmpathyLevel.DISMISSIVE,
                appropriateness=Appropriateness.APPROPRIATE,
            )
            
            state.interpersonal.trust += classification.get_trust_delta()
            state.interpersonal.frustration += classification.get_frustration_delta()
            state.interpersonal.clamp()
        
        # Should have low trust and high frustration
        assert state.interpersonal.trust < 0.5
        assert state.interpersonal.frustration > 0.3
        
        # Should trigger escalation
        assert state.interpersonal.should_escalate() is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
