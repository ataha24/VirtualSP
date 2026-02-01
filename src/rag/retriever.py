"""
Knowledge Retriever for RAG

Provides disease-specific content for realistic patient responses.
Used for CONTENT (symptom phrasing), not BEHAVIOR (that's state-controlled).
"""

from typing import List, Optional
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass
class RetrievedKnowledge:
    """Retrieved knowledge chunk"""
    content: str
    category: str  # e.g., "symptom_phrasing", "temporal_pattern"
    relevance: float
    source: str


class KnowledgeRetriever:
    """
    Retrieves domain knowledge for realistic patient responses.
    
    For the initial implementation, uses a simple keyword-based lookup.
    Can be upgraded to vector embeddings for production.
    """
    
    def __init__(self, knowledge_dir: str = None):
        self.knowledge_dir = knowledge_dir
        self.knowledge_base = {}
        self._load_knowledge()
    
    def _load_knowledge(self):
        """Load knowledge from files or initialize with embedded knowledge"""
        # Embedded neurology knowledge for stroke presentations
        self.knowledge_base = {
            "stroke_symptoms": {
                "mca": {
                    "motor": [
                        "My arm feels heavy, like I can't lift it properly",
                        "I tried to pick up my coffee and I just couldn't hold it",
                        "My hand isn't working right",
                        "It's like my arm went to sleep but won't wake up",
                    ],
                    "facial": [
                        "My face feels weird on one side",
                        "I noticed my smile looks crooked in the mirror",
                        "The left side of my face feels droopy",
                        "My cheek feels numb",
                    ],
                    "speech": [
                        "I'm having trouble finding the right words",
                        "People say I'm not making sense but I think I am",
                        "It's like the words are stuck",
                        "I know what I want to say but it comes out wrong",
                    ],
                    "timing": [
                        "It came on suddenly this morning",
                        "I woke up and something was wrong",
                        "It happened all at once, not gradually",
                        "One minute I was fine, the next this started",
                    ],
                },
                "brainstem": {
                    "vertigo": [
                        "The room is spinning like I'm on a merry-go-round",
                        "I feel like I'm going to fall over",
                        "Everything is moving even when I'm sitting still",
                        "I feel dizzy but it's not like regular dizziness",
                    ],
                    "diplopia": [
                        "I'm seeing double",
                        "There's two of everything",
                        "Things look blurry and split",
                    ],
                    "dysphagia": [
                        "I'm having trouble swallowing",
                        "Food gets stuck in my throat",
                        "I choked on my water this morning",
                    ],
                    "ataxia": [
                        "I'm walking like I'm drunk but I haven't had anything",
                        "I keep stumbling",
                        "My balance is all off",
                    ],
                },
            },
            "temporal_patterns": {
                "stroke": [
                    "Sudden onset, maximum deficit at start",
                    "No gradual progression over hours",
                    "Patient often knows exact time it started",
                ],
                "progressive": [
                    "Getting worse over hours or days",
                    "Started mild, now more severe",
                    "New symptoms appearing over time",
                ],
                "tia": [
                    "Symptoms resolved within minutes to hours",
                    "Complete return to baseline",
                    "May have happened before",
                ],
            },
            "red_flag_responses": {
                "worst_headache": [
                    "This is the worst headache of my life",
                    "It feels like someone hit me with a baseball bat",
                    "I've never felt anything like this",
                ],
                "sudden_onset": [
                    "It happened so suddenly",
                    "I remember exactly when it started",
                    "One second I was fine, the next I wasn't",
                ],
            },
            "health_literacy_variants": {
                "high": {
                    "weakness": "I'm experiencing unilateral weakness in my right arm",
                    "numbness": "I have paresthesias in my face",
                    "vision": "I'm having some visual disturbances",
                },
                "medium": {
                    "weakness": "My arm feels weak on one side",
                    "numbness": "My face is numb and tingly",
                    "vision": "My vision is messed up",
                },
                "low": {
                    "weakness": "My arm don't work right",
                    "numbness": "My face feels funny",
                    "vision": "Can't see good",
                },
            },
        }
    
    def retrieve(
        self,
        query: str,
        category: str = None,
        top_k: int = 3,
    ) -> List[RetrievedKnowledge]:
        """
        Retrieve relevant knowledge chunks.
        
        For now, uses simple keyword matching.
        Can be upgraded to embeddings/vector search.
        """
        results = []
        query_lower = query.lower()
        
        # Simple keyword-based matching
        keywords = query_lower.split()
        
        def search_dict(d, path=""):
            if isinstance(d, dict):
                for key, value in d.items():
                    new_path = f"{path}/{key}" if path else key
                    search_dict(value, new_path)
            elif isinstance(d, list):
                for item in d:
                    if isinstance(item, str):
                        # Score by keyword overlap
                        score = sum(1 for kw in keywords if kw in item.lower())
                        if score > 0:
                            results.append(RetrievedKnowledge(
                                content=item,
                                category=path.split("/")[0] if path else "general",
                                relevance=score / len(keywords),
                                source="embedded_knowledge",
                            ))
        
        search_dict(self.knowledge_base)
        
        # Sort by relevance and return top_k
        results.sort(key=lambda x: x.relevance, reverse=True)
        return results[:top_k]
    
    def get_symptom_phrasing(
        self,
        symptom_type: str,
        stroke_type: str = "mca",
        health_literacy: float = 0.5,
    ) -> Optional[str]:
        """
        Get realistic symptom phrasing based on literacy level.
        """
        try:
            symptoms = self.knowledge_base["stroke_symptoms"].get(stroke_type, {})
            phrases = symptoms.get(symptom_type, [])
            
            if not phrases:
                return None
            
            # Could add literacy-based selection
            import random
            return random.choice(phrases)
        except:
            return None
    
    def get_temporal_pattern(self, pattern_type: str = "stroke") -> List[str]:
        """Get temporal pattern descriptions"""
        return self.knowledge_base.get("temporal_patterns", {}).get(pattern_type, [])
