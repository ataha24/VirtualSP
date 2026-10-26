"""
Case Definitions

Structure for defining SP cases with all initial parameters.
"""

from dataclasses import dataclass, field
from typing import List, Optional
import json
from pathlib import Path


@dataclass
class PatientPersona:
    """Patient personality and background"""
    name: str
    age: int
    gender: str
    occupation: str
    
    # Initial interpersonal state
    initial_trust: float = 0.5
    health_literacy: float = 0.5
    emotional_volatility: float = 0.3
    defensiveness: float = 0.3
    anxiety_baseline: float = 0.3
    
    # Social context
    sdoh_stressors: List[str] = field(default_factory=list)
    support_system: str = ""
    sensitive_topics: List[str] = field(default_factory=list)


@dataclass
class SymptomDefinition:
    """Symptom as defined in case file"""
    name: str
    layperson_description: str
    medical_term: str
    onset: str
    severity: float
    localization_value: float = 0.5
    
    # Disclosure gating
    requires_trust: float = 0.3
    requires_specific_question: bool = False
    
    # Response variations by literacy level
    low_literacy_description: str = ""
    high_literacy_description: str = ""


@dataclass
class Case:
    """Complete case definition"""
    case_id: str
    diagnosis: str
    localization: str
    
    # Chief complaint is what patient says when asked "what brings you in"
    chief_complaint: str
    chief_complaint_variations: List[str] = field(default_factory=list)
    
    # Clinical content
    symptoms: List[SymptomDefinition] = field(default_factory=list)
    red_flags: List[str] = field(default_factory=list)
    
    # Patient persona
    persona: Optional[PatientPersona] = None
    
    # Expected diagnostic path
    expected_questions: List[str] = field(default_factory=list)
    key_findings: List[str] = field(default_factory=list)
    
    # Difficulty rating 1-10
    difficulty: int = 5
    
    # Available studies (labs and imaging)
    available_studies: dict = field(default_factory=dict)

    # Where the encounter happens, and what an examiner would observe
    setting: str = ""
    physical_findings: List[str] = field(default_factory=list)
    
    @classmethod
    def from_json(cls, json_path: str) -> "Case":
        """Load case from JSON file"""
        with open(json_path, 'r') as f:
            data = json.load(f)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> "Case":
        """Build a case from a decoded JSON object."""
        # Parse persona
        persona_data = data.get("persona", {})
        persona = PatientPersona(
            name=persona_data.get("name", "Patient"),
            age=persona_data.get("age", 50),
            gender=persona_data.get("gender", "unknown"),
            occupation=persona_data.get("occupation", ""),
            initial_trust=persona_data.get("initial_trust", 0.5),
            health_literacy=persona_data.get("health_literacy", 0.5),
            emotional_volatility=persona_data.get("emotional_volatility", 0.3),
            defensiveness=persona_data.get("defensiveness", 0.3),
            anxiety_baseline=persona_data.get("anxiety_baseline", 0.3),
            sdoh_stressors=persona_data.get("sdoh_stressors", []),
            support_system=persona_data.get("support_system", ""),
            sensitive_topics=persona_data.get("sensitive_topics", []),
        )
        
        # Parse symptoms
        symptoms = [
            SymptomDefinition(
                name=s["name"],
                layperson_description=s.get("layperson_description", s["name"]),
                medical_term=s.get("medical_term", s["name"]),
                onset=s.get("onset", "unknown"),
                severity=s.get("severity", 0.5),
                localization_value=s.get("localization_value", 0.5),
                requires_trust=s.get("requires_trust", 0.3),
                requires_specific_question=s.get("requires_specific_question", False),
                low_literacy_description=s.get("low_literacy", ""),
                high_literacy_description=s.get("high_literacy", ""),
            )
            for s in data.get("symptoms", [])
        ]
        
        return cls(
            case_id=data.get("case_id", "unknown"),
            diagnosis=data.get("diagnosis", "unknown"),
            localization=data.get("localization", "unknown"),
            chief_complaint=data.get("chief_complaint", "I don't feel well"),
            chief_complaint_variations=data.get("chief_complaint_variations", []),
            symptoms=symptoms,
            red_flags=data.get("red_flags", []),
            persona=persona,
            expected_questions=data.get("expected_questions", []),
            key_findings=data.get("key_findings", []),
            difficulty=data.get("difficulty", 5),
            available_studies=data.get("available_studies", {}),
            setting=(data.get("briefing") or {}).get("setting", ""),
            physical_findings=data.get("physical_findings", []),
        )
    
    def to_dict(self) -> dict:
        """Serialize case to dict"""
        return {
            "case_id": self.case_id,
            "diagnosis": self.diagnosis,
            "localization": self.localization,
            "chief_complaint": self.chief_complaint,
            "symptoms": [
                {
                    "name": s.name,
                    "layperson_description": s.layperson_description,
                    "onset": s.onset,
                    "severity": s.severity,
                }
                for s in self.symptoms
            ],
            "persona": {
                "name": self.persona.name if self.persona else "Patient",
                "age": self.persona.age if self.persona else 50,
            },
            "difficulty": self.difficulty,
            "available_studies": self.available_studies,
        }

    def to_full_dict(self) -> dict:
        """
        Lossless serialization — round-trips through from_dict().

        Used to carry dynamically generated (RAG) cases inside a session token,
        since they have no JSON file on disk to reload from.
        """
        return {
            "case_id": self.case_id,
            "diagnosis": self.diagnosis,
            "localization": self.localization,
            "chief_complaint": self.chief_complaint,
            "chief_complaint_variations": self.chief_complaint_variations,
            "symptoms": [
                {
                    "name": s.name,
                    "layperson_description": s.layperson_description,
                    "medical_term": s.medical_term,
                    "onset": s.onset,
                    "severity": s.severity,
                    "localization_value": s.localization_value,
                    "requires_trust": s.requires_trust,
                    "requires_specific_question": s.requires_specific_question,
                    "low_literacy": s.low_literacy_description,
                    "high_literacy": s.high_literacy_description,
                }
                for s in self.symptoms
            ],
            "red_flags": self.red_flags,
            "persona": {
                "name": self.persona.name,
                "age": self.persona.age,
                "gender": self.persona.gender,
                "occupation": self.persona.occupation,
                "initial_trust": self.persona.initial_trust,
                "health_literacy": self.persona.health_literacy,
                "emotional_volatility": self.persona.emotional_volatility,
                "defensiveness": self.persona.defensiveness,
                "anxiety_baseline": self.persona.anxiety_baseline,
                "sdoh_stressors": self.persona.sdoh_stressors,
                "support_system": self.persona.support_system,
                "sensitive_topics": self.persona.sensitive_topics,
            } if self.persona else {},
            "expected_questions": self.expected_questions,
            "key_findings": self.key_findings,
            "difficulty": self.difficulty,
            "available_studies": self.available_studies,
            "briefing": {"setting": self.setting},
            "physical_findings": self.physical_findings,
        }


def load_all_cases(cases_dir: str) -> List[Case]:
    """Load all cases from a directory"""
    cases = []
    cases_path = Path(cases_dir)
    
    for json_file in cases_path.glob("*.json"):
        try:
            case = Case.from_json(str(json_file))
            cases.append(case)
        except Exception as e:
            print(f"Error loading case {json_file}: {e}")
    
    return cases
