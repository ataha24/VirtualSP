"""
Patient State Models

The core innovation: explicit, auditable patient state that controls behavior.
"""

from dataclasses import dataclass, field
from typing import List, Set, Optional
from enum import Enum
import json


class DisclosureLevel(Enum):
    """How much detail the patient is willing to share"""
    FULL = "full"           # Clear, detailed, temporal
    PARTIAL = "partial"     # Vague, missing details
    MINIMAL = "minimal"     # One-word answers, evasive
    REFUSING = "refusing"   # Won't discuss


@dataclass
class Symptom:
    """Individual symptom with ground-truth timing and severity"""
    name: str                           # e.g., "right_arm_weakness"
    layperson_description: str          # e.g., "my arm feels heavy"
    onset: str                          # e.g., "6 hours ago"
    severity: float                     # 0.0 - 1.0
    localization_value: float = 0.5     # How useful for diagnosis
    
    # Disclosure gating
    requires_trust_level: float = 0.3   # Minimum trust to disclose
    requires_specific_question: bool = False  # Must ask directly
    disclosed: bool = False             # Has been revealed


@dataclass
class ClinicalState:
    """
    Ground truth clinical information.
    The patient 'knows' all of this, but may not disclose it.
    """
    diagnosis: str                      # e.g., "left_mca_stroke"
    localization: str                   # e.g., "left_MCA_territory"
    chief_complaint: str                # What they say first
    symptom_timeline: List[Symptom] = field(default_factory=list)
    red_flags: List[str] = field(default_factory=list)
    disclosed_symptoms: Set[str] = field(default_factory=set)
    discovered_studies: Set[str] = field(default_factory=set)  # Names of labs/imaging ordered
    
    def get_undisclosed_symptoms(self) -> List[Symptom]:
        """Symptoms that haven't been revealed yet"""
        return [s for s in self.symptom_timeline if not s.disclosed]
    
    def get_disclosable_symptoms(self, trust_level: float) -> List[Symptom]:
        """Symptoms that COULD be disclosed given current trust"""
        return [
            s for s in self.symptom_timeline 
            if not s.disclosed and s.requires_trust_level <= trust_level
        ]
    
    def disclose_symptom(self, symptom_name: str) -> Optional[Symptom]:
        """Mark symptom as disclosed and return it"""
        for symptom in self.symptom_timeline:
            if symptom.name == symptom_name and not symptom.disclosed:
                symptom.disclosed = True
                self.disclosed_symptoms.add(symptom_name)
                return symptom
        return None
    
    def disclose_study(self, study_name: str):
        """Mark a lab/imaging study as ordered/discovered"""
        self.discovered_studies.add(study_name)


@dataclass
class InterpersonalState:
    """
    The hidden interpersonal dynamics.
    This is what separates real SP interactions from chatbots.
    """
    # Core dynamics (0.0 - 1.0)
    trust: float = 0.5                  # Willingness to engage honestly
    emotional_volatility: float = 0.3   # How reactive to poor technique
    defensiveness: float = 0.3          # Resistance to sensitive topics
    frustration: float = 0.0            # Accumulated frustration
    
    # Patient characteristics (stable)
    health_literacy: float = 0.5        # Ability to describe symptoms medically
    anxiety_baseline: float = 0.3       # Default anxiety level
    
    # Conversation state
    rapport_established: bool = False
    emotional_escalation: bool = False
    
    def clamp(self):
        """Keep values in valid range"""
        self.trust = max(0.0, min(1.0, self.trust))
        self.emotional_volatility = max(0.0, min(1.0, self.emotional_volatility))
        self.defensiveness = max(0.0, min(1.0, self.defensiveness))
        self.frustration = max(0.0, min(1.0, self.frustration))
    
    def get_disclosure_level(self) -> DisclosureLevel:
        """Determine how forthcoming the patient is based on state"""
        if self.trust >= 0.7 and self.frustration < 0.3:
            return DisclosureLevel.FULL
        elif self.trust >= 0.4:
            return DisclosureLevel.PARTIAL
        elif self.trust >= 0.2:
            return DisclosureLevel.MINIMAL
        else:
            return DisclosureLevel.REFUSING
    
    def should_escalate(self) -> bool:
        """Check if emotional escalation should occur"""
        return (
            self.frustration > 0.6 and 
            self.emotional_volatility > 0.4 and 
            not self.emotional_escalation
        )


@dataclass
class SocialContext:
    """
    Social determinants that affect the encounter.
    """
    sdoh_stressors: List[str] = field(default_factory=list)  # e.g., ["no_insurance", "caregiver"]
    occupation: str = ""
    support_system: str = ""
    transportation: str = ""
    
    # Sensitive topics that trigger defensiveness
    sensitive_topics: List[str] = field(default_factory=list)


@dataclass
class PatientState:
    """
    Complete patient state - the heart of the system.
    
    This is what gets updated every turn and constrains response generation.
    """
    clinical: ClinicalState
    interpersonal: InterpersonalState
    social: SocialContext
    
    # Conversation tracking
    turn_count: int = 0
    conversation_history: List[dict] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Serialize for logging/debugging"""
        return {
            "turn_count": self.turn_count,
            "clinical": {
                "diagnosis": self.clinical.diagnosis,
                "disclosed_symptoms": list(self.clinical.disclosed_symptoms),
                "discovered_studies": list(self.clinical.discovered_studies),
                "total_symptoms": len(self.clinical.symptom_timeline),
            },
            "interpersonal": {
                "trust": self.interpersonal.trust,
                "frustration": self.interpersonal.frustration,
                "disclosure_level": self.interpersonal.get_disclosure_level().value,
                "emotional_escalation": self.interpersonal.emotional_escalation,
            },
            "social": {
                "stressors": self.social.sdoh_stressors,
            }
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


def create_initial_state(
    diagnosis: str,
    chief_complaint: str,
    symptoms: List[dict],
    red_flags: List[str],
    initial_trust: float = 0.5,
    health_literacy: float = 0.5,
    sdoh_stressors: List[str] = None
) -> PatientState:
    """
    Factory function to create initial patient state from case definition.
    """
    symptom_objects = [
        Symptom(
            name=s["name"],
            layperson_description=s.get("description", s["name"]),
            onset=s.get("onset", "unknown"),
            severity=s.get("severity", 0.5),
            localization_value=s.get("localization_value", 0.5),
            requires_trust_level=s.get("requires_trust", 0.3),
            requires_specific_question=s.get("requires_specific", False),
        )
        for s in symptoms
    ]
    
    clinical = ClinicalState(
        diagnosis=diagnosis,
        localization=diagnosis,  # Will be refined
        chief_complaint=chief_complaint,
        symptom_timeline=symptom_objects,
        red_flags=red_flags,
    )
    
    interpersonal = InterpersonalState(
        trust=initial_trust,
        health_literacy=health_literacy,
    )
    
    social = SocialContext(
        sdoh_stressors=sdoh_stressors or [],
    )
    
    return PatientState(
        clinical=clinical,
        interpersonal=interpersonal,
        social=social,
    )
