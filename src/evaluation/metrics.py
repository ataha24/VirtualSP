"""
Metrics Collector

Tracks and calculates evaluation metrics for SP simulation encounters.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
import json
from datetime import datetime


@dataclass
class TurnMetrics:
    """Metrics for a single turn"""
    turn_number: int
    question_type: str
    empathy_level: str
    trust_delta: float
    trust_after: float
    symptoms_disclosed: List[str]
    time_since_start: float  # seconds


@dataclass
class EncounterMetrics:
    """Complete metrics for an encounter"""
    session_id: str
    case_id: str
    diagnosis: str
    trainee_id: str
    
    # Summary metrics
    total_turns: int = 0
    total_time_seconds: float = 0
    
    # Diagnostic metrics
    symptoms_discovered: int = 0
    total_symptoms: int = 0
    discovery_rate: float = 0.0
    
    # Localization metrics
    correct_localization: bool = False
    turns_to_localization: Optional[int] = None
    
    # Communication metrics
    open_question_count: int = 0
    leading_question_count: int = 0
    empathic_count: int = 0
    dismissive_count: int = 0
    
    # State metrics
    initial_trust: float = 0.5
    final_trust: float = 0.5
    trust_variance: float = 0.0
    emotional_escalation_occurred: bool = False
    
    # Efficiency
    information_yield_per_turn: float = 0.0
    
    # Turn-by-turn data
    turn_history: List[TurnMetrics] = field(default_factory=list)
    trust_trajectory: List[float] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "case_id": self.case_id,
            "diagnosis": self.diagnosis,
            "trainee_id": self.trainee_id,
            "total_turns": self.total_turns,
            "total_time_seconds": self.total_time_seconds,
            "symptoms_discovered": self.symptoms_discovered,
            "total_symptoms": self.total_symptoms,
            "discovery_rate": self.discovery_rate,
            "correct_localization": self.correct_localization,
            "turns_to_localization": self.turns_to_localization,
            "open_question_rate": self.open_question_count / max(1, self.total_turns),
            "leading_question_rate": self.leading_question_count / max(1, self.total_turns),
            "empathy_rate": self.empathic_count / max(1, self.total_turns),
            "dismissive_rate": self.dismissive_count / max(1, self.total_turns),
            "initial_trust": self.initial_trust,
            "final_trust": self.final_trust,
            "trust_variance": self.trust_variance,
            "emotional_escalation": self.emotional_escalation_occurred,
            "information_yield_per_turn": self.information_yield_per_turn,
            "trust_trajectory": self.trust_trajectory,
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


class MetricsCollector:
    """
    Collects and calculates metrics for encounter evaluation.
    """
    
    def __init__(self):
        self.current_metrics: Optional[EncounterMetrics] = None
        self.start_time: Optional[datetime] = None
    
    def start_encounter(
        self,
        session_id: str,
        case_id: str,
        diagnosis: str,
        trainee_id: str,
        total_symptoms: int,
        initial_trust: float,
    ) -> None:
        """Initialize metrics for a new encounter"""
        self.start_time = datetime.now()
        self.current_metrics = EncounterMetrics(
            session_id=session_id,
            case_id=case_id,
            diagnosis=diagnosis,
            trainee_id=trainee_id,
            total_symptoms=total_symptoms,
            initial_trust=initial_trust,
        )
        self.current_metrics.trust_trajectory.append(initial_trust)
    
    def record_turn(
        self,
        turn_number: int,
        question_type: str,
        empathy_level: str,
        trust_delta: float,
        trust_after: float,
        symptoms_disclosed: List[str],
    ) -> None:
        """Record metrics for a single turn"""
        if not self.current_metrics:
            return
        
        time_since_start = (datetime.now() - self.start_time).total_seconds() if self.start_time else 0
        
        turn_metrics = TurnMetrics(
            turn_number=turn_number,
            question_type=question_type,
            empathy_level=empathy_level,
            trust_delta=trust_delta,
            trust_after=trust_after,
            symptoms_disclosed=symptoms_disclosed,
            time_since_start=time_since_start,
        )
        
        self.current_metrics.turn_history.append(turn_metrics)
        self.current_metrics.trust_trajectory.append(trust_after)
        self.current_metrics.total_turns = turn_number
        
        # Update counts
        if question_type == "open":
            self.current_metrics.open_question_count += 1
        elif question_type == "leading":
            self.current_metrics.leading_question_count += 1
        
        if empathy_level == "empathic":
            self.current_metrics.empathic_count += 1
        elif empathy_level == "dismissive":
            self.current_metrics.dismissive_count += 1
        
        # Update symptom count
        self.current_metrics.symptoms_discovered += len(symptoms_disclosed)
    
    def record_emotional_event(self, event_type: str) -> None:
        """Record an emotional event"""
        if not self.current_metrics:
            return
        
        if event_type == "escalation":
            self.current_metrics.emotional_escalation_occurred = True
    
    def record_localization_attempt(self, correct: bool, turn_number: int) -> None:
        """Record when trainee attempts localization"""
        if not self.current_metrics:
            return
        
        if correct:
            self.current_metrics.correct_localization = True
            if self.current_metrics.turns_to_localization is None:
                self.current_metrics.turns_to_localization = turn_number
    
    def finalize(self) -> EncounterMetrics:
        """Calculate final metrics and return"""
        if not self.current_metrics:
            raise ValueError("No encounter in progress")
        
        metrics = self.current_metrics
        
        # Calculate time
        if self.start_time:
            metrics.total_time_seconds = (datetime.now() - self.start_time).total_seconds()
        
        # Calculate discovery rate
        metrics.discovery_rate = metrics.symptoms_discovered / max(1, metrics.total_symptoms)
        
        # Calculate final trust
        if metrics.trust_trajectory:
            metrics.final_trust = metrics.trust_trajectory[-1]
            
            # Calculate trust variance
            if len(metrics.trust_trajectory) > 1:
                mean_trust = sum(metrics.trust_trajectory) / len(metrics.trust_trajectory)
                variance = sum((t - mean_trust) ** 2 for t in metrics.trust_trajectory) / len(metrics.trust_trajectory)
                metrics.trust_variance = variance
        
        # Calculate information yield per turn
        if metrics.total_turns > 0:
            metrics.information_yield_per_turn = metrics.symptoms_discovered / metrics.total_turns
        
        return metrics
    
    def compare_encounters(self, metrics_list: List[EncounterMetrics]) -> Dict:
        """Compare multiple encounters (for baseline comparison)"""
        if not metrics_list:
            return {}
        
        comparison = {
            "num_encounters": len(metrics_list),
            "avg_turns": sum(m.total_turns for m in metrics_list) / len(metrics_list),
            "avg_discovery_rate": sum(m.discovery_rate for m in metrics_list) / len(metrics_list),
            "avg_final_trust": sum(m.final_trust for m in metrics_list) / len(metrics_list),
            "escalation_rate": sum(1 for m in metrics_list if m.emotional_escalation_occurred) / len(metrics_list),
            "correct_localization_rate": sum(1 for m in metrics_list if m.correct_localization) / len(metrics_list),
            "avg_info_yield": sum(m.information_yield_per_turn for m in metrics_list) / len(metrics_list),
        }
        
        return comparison
