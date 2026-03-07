"""
Build dynamic neurology case packets from retrieved knowledge chunks.

The builder prioritizes clinically coherent symptom clusters so generated
chief complaints and follow-up symptoms remain conversationally plausible.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
import uuid
from typing import Dict, List, Optional

from ..models.case import Case, PatientPersona, SymptomDefinition
from .retriever import HybridRetriever
from .schemas import RetrievedKnowledge


def _slugify(text: str) -> str:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return "_".join(tokens[:6]) if tokens else "symptom"


def _infer_localization(query: str) -> str:
    q = query.lower()
    if "brainstem" in q or "medulla" in q or "wallenberg" in q or "posterior circulation" in q:
        return "brainstem"
    if "mca" in q or "aphasia" in q:
        return "left_mca"
    if "cerebell" in q or "ataxia" in q:
        return "cerebellar"
    if "spinal" in q:
        return "spinal_cord"
    return "general_neurology"


def _infer_red_flags(query: str, symptom_texts: List[str]) -> List[str]:
    combined = f"{query.lower()} {' '.join(symptom_texts).lower()}"
    flags: List[str] = []
    if any(k in combined for k in ["sudden", "abrupt", "within minutes", "hours ago"]):
        flags.append("sudden_onset")
    if any(k in combined for k in ["weakness", "numbness", "speech", "aphasia", "dysarthria", "facial droop"]):
        flags.append("focal_neurological_deficit")
    if any(k in combined for k in ["swallow", "dysphagia", "double vision", "diplopia", "vertigo"]):
        flags.append("posterior_circulation_features")
    if any(k in combined for k in ["fever", "neck stiffness", "photophobia"]):
        flags.append("infection_with_neurologic_signs")
    if "headache" in combined:
        flags.append("acute_headache_with_neurologic_symptoms")
    return flags or ["neurologic_red_flags_present"]


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


CASE_PROFILES: List[Dict[str, object]] = [
    {
        "id": "posterior_circulation_stroke",
        "diagnosis_label": "Posterior circulation ischemic stroke",
        "localization": "brainstem",
        "onset": "started suddenly about 2 hours ago",
        "trigger_terms": [
            "brainstem", "wallenberg", "posterior circulation", "vertigo", "dysphagia", "crossed sensory",
            "lateral medulla",
        ],
        "chief_templates": [
            "I suddenly developed severe spinning dizziness and trouble swallowing.",
            "About two hours ago, the room started spinning and now I keep choking on liquids.",
            "I got sudden vertigo with imbalance and swallowing trouble.",
        ],
        "expected_questions": [
            "When did this start and did it come on suddenly?",
            "Any swallowing difficulty, voice changes, or double vision?",
            "Any numbness pattern affecting face and body differently?",
            "Any trouble walking or severe imbalance?",
        ],
        "symptoms": [
            {
                "name": "acute_vertigo",
                "lay": "The room started spinning all of a sudden, and I can't stand steadily.",
                "medical": "acute vertigo with gait instability",
                "chief_phrase": "severe spinning dizziness",
                "keywords": ["vertigo", "spinning", "dizzy", "imbalance"],
                "required": True,
            },
            {
                "name": "dysphagia",
                "lay": "I keep choking when I try to drink water.",
                "medical": "oropharyngeal dysphagia",
                "chief_phrase": "trouble swallowing",
                "keywords": ["dysphagia", "swallow", "choking"],
                "required": True,
            },
            {
                "name": "crossed_sensory_loss",
                "lay": "One side of my face feels numb, but the opposite side of my body feels numb and tingly.",
                "medical": "crossed facial/body sensory findings",
                "chief_phrase": "numbness on opposite sides of my face and body",
                "keywords": ["crossed sensory", "numbness", "face numb", "body numb"],
                "required": False,
                "requires_specific_question": True,
            },
            {
                "name": "hoarseness",
                "lay": "My voice has sounded hoarse and weak since this started.",
                "medical": "dysphonia/hoarseness",
                "chief_phrase": "a suddenly hoarse voice",
                "keywords": ["hoarse", "voice"],
                "required": False,
                "requires_specific_question": True,
            },
            {
                "name": "gait_ataxia",
                "lay": "I veer to one side when I try to walk.",
                "medical": "truncal/gait ataxia",
                "chief_phrase": "being off balance when I walk",
                "keywords": ["ataxia", "balance", "walk"],
                "required": False,
            },
        ],
    },
    {
        "id": "left_mca_stroke",
        "diagnosis_label": "Left middle cerebral artery ischemic stroke",
        "localization": "left_mca",
        "onset": "started suddenly earlier today",
        "trigger_terms": [
            "mca", "left mca", "aphasia", "right arm weakness", "facial droop", "anterior circulation", "hemiparesis",
        ],
        "chief_templates": [
            "My right arm suddenly became weak and I can't get words out properly.",
            "This started suddenly: my right side feels weak and my speech is not coming out right.",
            "I suddenly developed right-sided weakness with trouble speaking.",
        ],
        "expected_questions": [
            "What exact time did symptoms begin?",
            "Any facial droop or weakness in the right arm/leg?",
            "Is speech slurred or are words hard to produce?",
            "Any headache, vision loss, or sensory symptoms?",
        ],
        "symptoms": [
            {
                "name": "right_arm_weakness",
                "lay": "My right arm suddenly felt weak and heavy.",
                "medical": "right arm hemiparesis",
                "chief_phrase": "right arm weakness",
                "keywords": ["right arm", "weakness", "hemiparesis"],
                "required": True,
            },
            {
                "name": "expressive_speech_difficulty",
                "lay": "I know what I want to say, but I can't get the words out.",
                "medical": "expressive aphasia",
                "chief_phrase": "trouble speaking",
                "keywords": ["speech", "aphasia", "words"],
                "required": True,
            },
            {
                "name": "facial_droop",
                "lay": "The right side of my face feels droopy.",
                "medical": "right lower facial weakness",
                "chief_phrase": "a droopy right face",
                "keywords": ["facial droop", "face"],
                "required": False,
            },
            {
                "name": "right_leg_weakness",
                "lay": "My right leg also feels weaker than normal.",
                "medical": "right leg weakness",
                "chief_phrase": "weakness in my right leg",
                "keywords": ["right leg", "weakness"],
                "required": False,
                "requires_specific_question": True,
            },
            {
                "name": "word_finding_pause",
                "lay": "I keep pausing because the words won't come quickly.",
                "medical": "word-finding difficulty",
                "chief_phrase": "pausing to find words",
                "keywords": ["word finding", "speech"],
                "required": False,
                "requires_specific_question": True,
            },
        ],
    },
    {
        "id": "multiple_sclerosis_relapse",
        "diagnosis_label": "Relapsing demyelinating syndrome",
        "localization": "general_neurology",
        "onset": "has been fluctuating for the last 2 weeks",
        "trigger_terms": ["multiple sclerosis", "demyelinating", "optic neuritis", "lhermitte", "relapsing"],
        "chief_templates": [
            "Over the last couple of weeks I've had worsening blurry vision and intermittent leg weakness.",
            "I've had episodes of neurologic symptoms that improve, then flare again, especially with heat.",
            "My vision and balance keep fluctuating over weeks.",
        ],
        "expected_questions": [
            "Have these symptoms happened in separate episodes before?",
            "Any vision changes, sensory symptoms, or balance issues?",
            "Do symptoms worsen with heat or fatigue?",
            "Any bladder urgency or bowel changes?",
        ],
        "symptoms": [
            {
                "name": "episodic_blurry_vision",
                "lay": "I've had episodes of blurry vision that improve and then come back.",
                "medical": "episodic visual disturbance consistent with optic neuritis history",
                "chief_phrase": "blurry vision episodes",
                "keywords": ["blurry vision", "optic neuritis", "vision"],
                "required": True,
            },
            {
                "name": "intermittent_leg_weakness",
                "lay": "My leg weakness comes and goes over days to weeks.",
                "medical": "intermittent lower-extremity weakness",
                "chief_phrase": "on-and-off leg weakness",
                "keywords": ["leg weakness", "intermittent"],
                "required": True,
            },
            {
                "name": "lhermitte_like_sensation",
                "lay": "I get an electric-shock sensation down my back when I bend my neck.",
                "medical": "Lhermitte phenomenon",
                "chief_phrase": "electric-shock sensations with neck flexion",
                "keywords": ["lhermitte", "electric shock", "neck"],
                "required": False,
                "requires_specific_question": True,
            },
            {
                "name": "bladder_urgency",
                "lay": "I've had new urinary urgency and a few near accidents.",
                "medical": "neurogenic bladder symptoms",
                "chief_phrase": "new bladder urgency",
                "keywords": ["bladder", "urgency"],
                "required": False,
                "requires_specific_question": True,
            },
            {
                "name": "heat_related_worsening",
                "lay": "Everything gets worse when I'm overheated or exhausted.",
                "medical": "Uhthoff-like worsening with heat/fatigue",
                "chief_phrase": "symptoms worsening with heat",
                "keywords": ["heat", "fatigue"],
                "required": False,
            },
        ],
    },
    {
        "id": "focal_to_bilateral_seizure",
        "diagnosis_label": "New-onset focal to bilateral tonic-clonic seizure",
        "localization": "general_neurology",
        "onset": "occurred suddenly today",
        "trigger_terms": ["seizure", "convulsion", "loss of consciousness", "postictal", "tongue bite"],
        "chief_templates": [
            "I blacked out suddenly and was told I had a shaking episode.",
            "I suddenly lost consciousness and woke up confused.",
            "My family says I had a seizure and I don't remember it.",
        ],
        "expected_questions": [
            "Was there any warning aura before the event?",
            "How long did the shaking last and was there tongue biting?",
            "How long did confusion last afterward?",
            "Any sleep deprivation, alcohol withdrawal, or medication triggers?",
        ],
        "symptoms": [
            {
                "name": "loss_of_consciousness",
                "lay": "I blacked out and don't remember the event itself.",
                "medical": "loss of consciousness during seizure event",
                "chief_phrase": "sudden blackout",
                "keywords": ["blacked out", "loss of consciousness"],
                "required": True,
            },
            {
                "name": "witnessed_convulsion",
                "lay": "My family said my whole body was shaking for about a minute.",
                "medical": "generalized convulsive activity",
                "chief_phrase": "a witnessed shaking episode",
                "keywords": ["shaking", "convulsion", "seizure"],
                "required": True,
            },
            {
                "name": "tongue_bite",
                "lay": "I bit my tongue during the episode.",
                "medical": "lateral tongue biting",
                "chief_phrase": "a tongue bite",
                "keywords": ["tongue bite"],
                "required": False,
                "requires_specific_question": True,
            },
            {
                "name": "postictal_confusion",
                "lay": "I felt confused and exhausted for a while afterward.",
                "medical": "postictal confusion",
                "chief_phrase": "confusion afterward",
                "keywords": ["confused", "postictal"],
                "required": False,
            },
            {
                "name": "sleep_deprivation_trigger",
                "lay": "I've been very sleep-deprived and stressed lately.",
                "medical": "possible provocation from sleep deprivation/stress",
                "chief_phrase": "poor sleep before the event",
                "keywords": ["sleep", "stress"],
                "required": False,
                "requires_specific_question": True,
            },
        ],
    },
    {
        "id": "myasthenia_pattern",
        "diagnosis_label": "Myasthenic fatigable weakness pattern",
        "localization": "general_neurology",
        "onset": "has progressed over several weeks",
        "trigger_terms": ["myasthenia", "ptosis", "fatigable", "neuromuscular junction", "diplopia"],
        "chief_templates": [
            "My eyelids and speech get worse later in the day, especially when I'm tired.",
            "I have weakness that worsens with repeated activity and improves with rest.",
            "By evening I have droopy eyelids with chewing and speech fatigue.",
        ],
        "expected_questions": [
            "Does weakness worsen with repeated use and improve with rest?",
            "Any fluctuating ptosis or double vision?",
            "Any chewing or swallowing fatigue late in the day?",
            "Any breathing changes or rapid progression?",
        ],
        "symptoms": [
            {
                "name": "fatigable_ptosis",
                "lay": "My eyelids droop more as the day goes on.",
                "medical": "fatigable ptosis",
                "chief_phrase": "droopy eyelids later in the day",
                "keywords": ["ptosis", "droopy eyelids"],
                "required": True,
            },
            {
                "name": "bulbar_fatigue",
                "lay": "Chewing and swallowing become harder when I'm tired.",
                "medical": "fatigable bulbar weakness",
                "chief_phrase": "fatigue with chewing and swallowing",
                "keywords": ["swallow", "chewing", "bulbar"],
                "required": True,
            },
            {
                "name": "speech_fatigue",
                "lay": "My speech gets slurred after I talk for a while.",
                "medical": "fatigable dysarthria",
                "chief_phrase": "slurred speech after talking",
                "keywords": ["speech", "dysarthria"],
                "required": False,
            },
            {
                "name": "activity_related_weakness",
                "lay": "I feel weaker after repeated activity, but better after rest.",
                "medical": "activity-related fatigable weakness",
                "chief_phrase": "weakness that improves with rest",
                "keywords": ["fatigable", "rest"],
                "required": False,
            },
        ],
    },
    {
        "id": "meningitis_pattern",
        "diagnosis_label": "Acute meningitis syndrome",
        "localization": "general_neurology",
        "onset": "began rapidly in the last 24 hours",
        "trigger_terms": ["meningitis", "fever", "neck stiffness", "photophobia", "infection"],
        "chief_templates": [
            "I developed a severe headache with fever and a very stiff neck.",
            "Since yesterday I've had headache, fever, and neck pain with light sensitivity.",
            "I feel very sick with fever, headache, and neck stiffness.",
        ],
        "expected_questions": [
            "When did fever and headache begin?",
            "Any neck stiffness, photophobia, or vomiting?",
            "Any recent sick contacts, travel, or immunosuppression?",
            "Any confusion, rash, or altered mental status?",
        ],
        "symptoms": [
            {
                "name": "fever_headache",
                "lay": "I developed a severe headache with fever very quickly.",
                "medical": "acute febrile headache",
                "chief_phrase": "fever with severe headache",
                "keywords": ["fever", "headache"],
                "required": True,
            },
            {
                "name": "neck_stiffness",
                "lay": "My neck is very stiff and painful.",
                "medical": "nuchal rigidity",
                "chief_phrase": "a stiff painful neck",
                "keywords": ["neck stiffness", "nuchal rigidity"],
                "required": True,
            },
            {
                "name": "photophobia",
                "lay": "Bright light makes the headache much worse.",
                "medical": "photophobia",
                "chief_phrase": "light sensitivity",
                "keywords": ["photophobia", "light"],
                "required": False,
            },
            {
                "name": "nausea_vomiting",
                "lay": "I've felt nauseated and have vomited twice.",
                "medical": "nausea and vomiting",
                "chief_phrase": "nausea and vomiting",
                "keywords": ["nausea", "vomit"],
                "required": False,
            },
        ],
    },
    {
        "id": "migraine_with_aura",
        "diagnosis_label": "Migraine with neurologic aura",
        "localization": "general_neurology",
        "onset": "started gradually over the last few hours",
        "trigger_terms": ["migraine", "aura", "headache", "photophobia", "stroke mimic"],
        "chief_templates": [
            "I developed visual zig-zags followed by a throbbing headache and temporary numbness.",
            "I had my usual aura first, then a severe one-sided headache with neurologic symptoms.",
            "My headache started after visual changes and then numbness spread up my arm.",
        ],
        "expected_questions": [
            "What sequence did visual, sensory, and headache symptoms follow?",
            "Are symptoms spreading gradually or appearing all at once?",
            "Any prior similar episodes or migraine history?",
            "Any persistent deficits after headache resolves?",
        ],
        "symptoms": [
            {
                "name": "visual_aura",
                "lay": "I saw shimmering zig-zag lights before the headache started.",
                "medical": "positive visual aura",
                "chief_phrase": "visual aura",
                "keywords": ["visual", "aura", "zig-zag"],
                "required": True,
            },
            {
                "name": "unilateral_headache",
                "lay": "Then I developed a pounding headache on one side.",
                "medical": "unilateral throbbing headache",
                "chief_phrase": "a one-sided throbbing headache",
                "keywords": ["headache", "throbbing"],
                "required": True,
            },
            {
                "name": "spreading_numbness",
                "lay": "Numbness spread gradually from my hand up my arm.",
                "medical": "marching sensory aura",
                "chief_phrase": "gradually spreading numbness",
                "keywords": ["numbness", "spread", "sensory"],
                "required": False,
            },
            {
                "name": "photophobia",
                "lay": "I'm very sensitive to bright light and noise during these episodes.",
                "medical": "photophobia/phonophobia",
                "chief_phrase": "light and sound sensitivity",
                "keywords": ["light", "sound", "photophobia"],
                "required": False,
                "requires_specific_question": True,
            },
        ],
    },
]


GENERAL_FALLBACK_PROFILE: Dict[str, object] = {
    "id": "general_neurology",
    "diagnosis_label": "Undifferentiated focal neurologic syndrome",
    "localization": "general_neurology",
    "onset": "started earlier today",
    "trigger_terms": [],
    "chief_templates": [
        "I feel neurologically off with dizziness, numbness, and speech difficulty.",
        "I suddenly noticed dizziness and numbness with trouble concentrating.",
        "I don't feel right neurologically and my symptoms are getting worse.",
    ],
    "expected_questions": [
        "When did symptoms begin and what came first?",
        "Any focal weakness, speech changes, visual symptoms, or gait trouble?",
        "Any associated headache, fever, or loss of consciousness?",
        "Any prior episodes or known neurologic conditions?",
    ],
    "symptoms": [
        {
            "name": "dizziness",
            "lay": "I feel dizzy and unsteady.",
            "medical": "nonspecific dizziness",
            "chief_phrase": "dizziness",
            "keywords": [],
            "required": True,
        },
        {
            "name": "limb_numbness",
            "lay": "I noticed numbness in one arm.",
            "medical": "focal limb paresthesia",
            "chief_phrase": "arm numbness",
            "keywords": [],
            "required": True,
        },
        {
            "name": "speech_difficulty",
            "lay": "My speech feels harder than usual.",
            "medical": "subjective speech difficulty",
            "chief_phrase": "speech difficulty",
            "keywords": [],
            "required": False,
        },
        {
            "name": "visual_disturbance",
            "lay": "My vision has felt off and harder to focus.",
            "medical": "visual disturbance",
            "chief_phrase": "visual changes",
            "keywords": [],
            "required": False,
        },
    ],
}


def _profile_score(profile: Dict[str, object], query_text: str, retrieved_text: str, inferred_localization: str) -> int:
    score = 0
    for term in profile.get("trigger_terms", []):
        term_lower = str(term).lower()
        if term_lower and term_lower in query_text:
            score += 3
        if term_lower and term_lower in retrieved_text:
            score += 1

    profile_localization = str(profile.get("localization", ""))
    if inferred_localization == profile_localization:
        score += 1
    if "stroke" in query_text and "stroke" in str(profile.get("id", "")):
        score += 2
    return score


def _select_profile(query: str, hits: List[RetrievedKnowledge]) -> Dict[str, object]:
    query_text = _normalize_text(query)
    retrieved_text = _normalize_text(" ".join(hit.content for hit in hits[:10]))
    inferred_localization = _infer_localization(query)

    best_profile = GENERAL_FALLBACK_PROFILE
    best_score = -1
    for profile in CASE_PROFILES:
        score = _profile_score(profile, query_text, retrieved_text, inferred_localization)
        if score > best_score:
            best_score = score
            best_profile = profile

    if best_score <= 0:
        # Localization-guided fallback when no profile is strongly matched by keywords.
        for profile in CASE_PROFILES:
            if profile.get("localization") == inferred_localization:
                return profile
        return GENERAL_FALLBACK_PROFILE

    return best_profile


def _select_symptom_templates(profile: Dict[str, object], query: str, hits: List[RetrievedKnowledge]) -> List[Dict[str, object]]:
    symptom_templates = list(profile.get("symptoms", []))
    if not symptom_templates:
        return []

    query_text = _normalize_text(query)
    hit_text = _normalize_text(" ".join(hit.content for hit in hits[:10]))

    required = [s for s in symptom_templates if s.get("required", False)]
    optional = [s for s in symptom_templates if not s.get("required", False)]

    def _optional_score(template: Dict[str, object]) -> int:
        keywords = [str(k).lower() for k in template.get("keywords", [])]
        score = 0
        for keyword in keywords:
            if keyword in query_text:
                score += 3
            if keyword in hit_text:
                score += 1
        return score

    optional.sort(key=_optional_score, reverse=True)
    selected = required + optional
    if len(selected) < 4:
        selected = (selected + symptom_templates)[:4]
    return selected[:6]


def _build_symptom_definitions(
    templates: List[Dict[str, object]],
    onset: str,
) -> List[SymptomDefinition]:
    definitions: List[SymptomDefinition] = []
    for idx, item in enumerate(templates):
        lay_text = str(item.get("lay", "")).strip()
        medical = str(item.get("medical", lay_text)).strip()
        severity = max(0.25, 0.88 - (idx * 0.09))
        definitions.append(
            SymptomDefinition(
                name=_slugify(str(item.get("name", f"symptom_{idx}"))),
                layperson_description=lay_text,
                medical_term=medical,
                onset=onset,
                severity=severity,
                localization_value=min(0.95, 0.55 + (idx * 0.07)),
                requires_trust=min(0.78, 0.18 + (idx * 0.11)),
                requires_specific_question=bool(item.get("requires_specific_question", idx >= 3)),
            )
        )
    return definitions


def _build_chief_complaints(profile: Dict[str, object], templates: List[Dict[str, object]]) -> (str, List[str]):
    profile_templates = [str(t) for t in profile.get("chief_templates", []) if str(t).strip()]
    if not profile_templates:
        profile_templates = ["I don't feel right neurologically."]

    chief = profile_templates[0]
    if templates:
        # If profile template is generic, keep it clinically grounded with top symptom phrases.
        phrases = [str(t.get("chief_phrase", "")).strip() for t in templates[:2] if str(t.get("chief_phrase", "")).strip()]
        if chief.lower().startswith("i don't feel right") and phrases:
            if len(phrases) >= 2:
                chief = f"I've been having {phrases[0]} with {phrases[1]}."
            else:
                chief = f"I've been having {phrases[0]}."

    variations = profile_templates[:3]
    if chief not in variations:
        variations = [chief] + variations[:2]
    return chief, variations


@dataclass
class BuiltCasePacket:
    case: Case
    query: str
    retrieved_sources: List[dict]


class RAGCaseBuilder:
    """
    Build a dynamic case from retrieval context.
    """

    def __init__(self, retriever: Optional[HybridRetriever]):
        self.retriever = retriever

    def build_case(
        self,
        query: str,
        difficulty: int = 6,
        persona_preset: str = "guarded",
    ) -> BuiltCasePacket:
        hits: List[RetrievedKnowledge] = []
        if self.retriever:
            hits = self.retriever.retrieve(
                query=query,
                top_k=8,
                context_filters={
                    "difficulty": difficulty,
                    "intent": "initial_case_packet",
                },
            )

        profile = _select_profile(query=query, hits=hits)
        symptom_templates = _select_symptom_templates(profile=profile, query=query, hits=hits)
        onset = str(profile.get("onset", "started earlier today"))
        symptom_defs = _build_symptom_definitions(templates=symptom_templates, onset=onset)
        chief_complaint, chief_variations = _build_chief_complaints(profile=profile, templates=symptom_templates)

        persona_map = {
            "cooperative": dict(initial_trust=0.7, emotional_volatility=0.2, defensiveness=0.2, anxiety_baseline=0.3),
            "anxious": dict(initial_trust=0.45, emotional_volatility=0.45, defensiveness=0.35, anxiety_baseline=0.7),
            "guarded": dict(initial_trust=0.5, emotional_volatility=0.3, defensiveness=0.35, anxiety_baseline=0.45),
        }
        profile_traits = persona_map.get(persona_preset, persona_map["guarded"])

        diagnosis_label = str(profile.get("diagnosis_label", "Neurologic syndrome"))
        localization = str(profile.get("localization", _infer_localization(query)))
        case_id = f"rag_{_slugify(query)}_{str(uuid.uuid4())[:8]}"

        key_findings = [s.medical_term for s in symptom_defs[:4]]
        red_flags = _infer_red_flags(query=query, symptom_texts=[s.layperson_description for s in symptom_defs])
        expected_questions = [str(q) for q in profile.get("expected_questions", [])]

        case = Case(
            case_id=case_id,
            diagnosis=f"RAG-generated neurology case: {diagnosis_label}",
            localization=localization,
            chief_complaint=chief_complaint,
            chief_complaint_variations=chief_variations,
            symptoms=symptom_defs,
            red_flags=red_flags,
            persona=PatientPersona(
                name="RAG Patient",
                age=56,
                gender="unknown",
                occupation="unknown",
                initial_trust=profile_traits["initial_trust"],
                health_literacy=0.55,
                emotional_volatility=profile_traits["emotional_volatility"],
                defensiveness=profile_traits["defensiveness"],
                anxiety_baseline=profile_traits["anxiety_baseline"],
                sdoh_stressors=[],
                support_system="family nearby",
                sensitive_topics=["stress", "function", "work limitations"],
            ),
            expected_questions=expected_questions,
            key_findings=key_findings,
            difficulty=max(1, min(10, int(difficulty))),
        )

        return BuiltCasePacket(
            case=case,
            query=query,
            retrieved_sources=[
                {
                    "chunk_id": hit.chunk_id,
                    "source_file": hit.source_file,
                    "page": hit.page,
                    "score": round(hit.score, 4),
                }
                for hit in hits
            ],
        )
