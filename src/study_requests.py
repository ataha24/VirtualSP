"""Shared, whole-word study names used by classification and discovery."""

import re
from typing import Optional


# Keep modalities separate: CT must never match CTA, nor MRI match MRA.
STUDY_ALIASES = {
    "MRI": ("mri", "magnetic resonance imaging"),
    "MRA": ("mra", "magnetic resonance angiography"),
    "CT": ("ct", "computed tomography", "cat scan"),
    "CTA": ("cta", "ct angiography", "ct angiogram"),
    "CBC": ("cbc", "complete blood count"),
    # No case has a separate CMP; it contains the BMP, so chemistry requests return the BMP.
    "BMP": ("bmp", "basic metabolic panel", "cmp", "comprehensive metabolic panel", "metabolic panel",
            "chem panel", "chemistry panel", "chemistries", "chem", "chems", "gen chem",
            "general chemistry", "chem 7", "chem7", "chem 14", "chem14", "electrolytes", "lytes"),
    "glucose": ("glucose", "blood sugar"),
    "coagulation": ("coagulation", "coagulation studies", "coags", "pt", "inr", "ptt"),
    "lipid": ("lipid panel", "lipids", "cholesterol"),
    "HbA1c": ("hba1c", "a1c", "hemoglobin a1c"),
    "TSH": ("tsh", "thyroid stimulating hormone"),
    "CSF": ("csf", "cerebrospinal fluid", "lumbar puncture", "spinal tap"),
    "AChR": ("achr", "acetylcholine receptor", "achr antibodies", "achr antibody panel"),
    "syphilis": ("syphilis", "syphilis serology", "rpr", "vdrl"),
    "EEG": ("eeg", "electroencephalogram"),
    "EKG": ("ekg", "ecg", "electrocardiogram", "electrocardiography"),
    "labs": ("lab", "labs", "laboratory tests", "lab tests", "blood work", "bloodwork", "blood test",
             "blood tests", "bloods"),
    "imaging": ("imaging", "scan", "scans"),
}


MODALITIES = {"MRI", "MRA", "CT", "CTA"}


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _study_mentions(normalized: str) -> list[tuple[int, int, str]]:
    matches = []
    for key, aliases in STUDY_ALIASES.items():
        for alias in aliases:
            plural = "s?" if alias in {"mri", "mra", "ct", "cta", "cbc", "bmp", "cmp", "eeg", "ekg", "ecg"} else ""
            for match in re.finditer(rf"\b{re.escape(alias)}{plural}\b", normalized):
                matches.append((match.start(), match.end(), key))
    accepted = []
    for start, end, key in sorted(matches, key=lambda item: -(item[1] - item[0])):
        if not any(start < other_end and end > other_start for other_start, other_end, _ in accepted):
            accepted.append((start, end, key))
    return sorted(accepted)


def study_request_types(text: str) -> list[str]:
    """Return all mentioned types; longer aliases take precedence over overlaps."""
    return list(dict.fromkeys(key for _, _, key in _study_mentions(_normalize(text))))


def _regions(text: str) -> set[str]:
    aliases = {
        "head": ("brain", "head"),
        "neck": ("neck", "cervical"),
        "chest": ("chest", "thorax"),
        "abdomen": ("abdomen", "abdominal"),
        "pelvis": ("pelvis", "pelvic"),
        "lumbar": ("lumbar",),
        "thoracic": ("thoracic",),
    }
    return {region for region, terms in aliases.items()
            if any(re.search(rf"\b{term}\b", text) for term in terms)}


def _specific_categories(specific: set[str]) -> set[str]:
    return {"imaging" if key in MODALITIES | {"EEG", "EKG"} else "labs" for key in specific}


def unspecified_request(utterance: str) -> Optional[str]:
    """"labs" or "imaging" when that category is requested without naming a test in it."""
    requested = set(study_request_types(utterance))
    named = _specific_categories(requested - {"labs", "imaging"})
    return next((category for category in ("labs", "imaging") if category in requested and category not in named), None)


def matching_studies(utterance: str, available_studies: dict) -> list[str]:
    """Match explicitly named tests, never an empty substring.

    A generic request ("labs", "a scan") matches nothing: the learner must say
    which test (see unspecified_request). Generic words accompanying a named
    test ("CBC labs", "MRI scan") are ignored.
    """
    normalized = _normalize(utterance)
    mentions = _study_mentions(normalized)
    requested = {key for _, _, key in mentions}
    specific = requested - {"labs", "imaging"}
    specific_mentions = [mention for mention in mentions if mention[2] in specific]
    scopes = {}
    for index, (_, end, key) in enumerate(specific_mentions):
        next_start = specific_mentions[index + 1][0] if index + 1 < len(specific_mentions) else len(normalized)
        regions = _regions(normalized[end:next_start]) if key in MODALITIES else set()
        scopes.setdefault(key, []).append(regions)
    study_types = {
        category: [(study, set(study_request_types(study.get("name", ""))))
                   for study in available_studies.get(category, [])]
        for category in ("imaging", "labs")
    }
    matches = []
    for category, studies in study_types.items():
        for study, types in studies:
            name = _normalize(study.get("name", ""))
            exact_name = bool(name and not types and re.search(rf"\b{re.escape(name)}\b", normalized))
            named_match = any(
                any(not regions or regions <= _regions(name) for regions in scopes[key])
                for key in specific & types
            )
            if named_match or exact_name:
                matches.append(study["name"])
    return list(dict.fromkeys(matches))
