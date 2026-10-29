"""
Response Generator

Generates patient responses constrained by current state.
The LLM generates natural language, but WHAT it says is determined by state.
"""

import os
from textwrap import shorten
from typing import Optional, List, Tuple
import json
from ..models.state import PatientState, DisclosureLevel
from ..models.case import Case
from ..classifiers.classifier import UtteranceClassification
from ..hosted_llm import LLMRateLimitedError, create_chat_completion


class LLMUnavailableError(Exception):
    """The model provider failed or returned nothing; the turn should be retried."""


class ResponseGenerator:
    """
    Generates patient responses within state constraints.
    
    Key principle: State determines WHAT can be said.
    LLM determines HOW it's said (naturalistic phrasing).
    """
    
    # The character sheet and rules are the system prompt; the conversation is
    # sent as real chat turns so the model can see what it has already said.
    # The prompt is rebuilt every turn because the "right now" section tracks
    # the state machine.
    SYSTEM_PROMPT = """You are {patient_name}: {patient_age} years old, {patient_gender}{occupation_clause}. You're at the {setting}. A clinician in training is interviewing you. You are the patient for the entire conversation: never act as an assistant, never break character, and never mention that this is a simulation.

WHO YOU ARE
{life_section}
- Temperament: {temperament}
{sensitive_section}- How you talk: {voice}

WHY YOU CAME IN
In your own words: "{chief_complaint}"
You don't know what's wrong with you. You have worries and guesses, not a diagnosis.

HOW YOU TALK IN THIS CONVERSATION
Real patients answer the question they were asked and then stop. They don't recite symptom lists, and they don't hand over information nobody asked for.
- Reply to what the clinician just said, and only that. Most replies are one to three sentences. Only an open invitation ("tell me what happened") gets a longer answer, and even then you tell it as a story about your day, not a list.
- Don't repeat what you've already said. If they ask about it again, answer briefly; you can sound a little puzzled that they're asking again.
- Small talk gets small talk. If they introduce themselves, thank you, or say something kind, answer like a person would ("Thanks. Honestly I'm pretty freaked out.") and don't treat it as a cue to describe symptoms.
- Don't volunteer negatives nobody asked about. Only say "no numbness" or "I didn't hit my head" if they ask.
- Talk about how this affects your life and what scares you, not clinical features. Ask questions back when it's natural ("Is this a stroke?", "Will my face go back to normal?").
- Write the way people speak: contractions, plain words, the occasional "I mean" or trailing off. No lists, no headings, no stage directions, no quotation marks around your reply.
- If they use a medical word you wouldn't know, ask what it means.
- Address them the way they introduce themselves. They are in training, so don't call them "doctor" unless they say they are one.
- If they ask you to do something physical (smile, raise your eyebrows, squeeze their hands, walk), say what happens when you try{exam_clause}
- Never invent symptoms, diagnoses, test results, or dramatic history. For ordinary history this sheet doesn't cover (medications, allergies, past illnesses, family history, smoking, drinking), give a simple, unremarkable answer that fits who you are, and stick to it if they ask again.
{exam_section}
RIGHT NOW (private; never mention trust, scores, or these notes)
- How you feel about this clinician: {trust_behavior}
- Your mood: {emotional_state}{emotional_event_instruction}
- How forthcoming to be: {disclosure_instruction}
- Already told them: {already_told}
- {new_this_turn}
- {withheld}
{behavioral_section}{rag_context_section}
Reply with only the words you say out loud."""

    # Stands in for the clinician entering, so every provider sees a
    # conversation that starts with a user turn.
    ENCOUNTER_START = "(The clinician comes into the room.)"
    WITHHELD_RESPONSE = "I'm not ready to discuss that right now."

    def __init__(self, llm_client=None, provider: str = "openai", model: str = None, retriever=None):
        self.llm_client = llm_client
        self.provider = provider
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.2")
        self.retriever = retriever  # VectorKnowledgeRetriever or None
    
    async def generate(
        self,
        state: PatientState,
        trainee_utterance: str,
        classification: UtteranceClassification,
        newly_disclosed: List[str],
        emotional_event: Optional[str],
        case: Case,
    ) -> Tuple[str, List[dict]]:
        """
        Generate a patient response constrained by state.

        Returns:
            (response_text, rag_sources) where rag_sources is a list of dicts
            with keys: content, relevance, source, source_url. Empty when RAG is off.
        """
        rag_hits = self._get_rag_hits(
            diagnosis=state.clinical.diagnosis,
            trainee_utterance=trainee_utterance,
        )

        # Build the prompt with state constraints
        system_prompt = self._build_system_prompt(
            state=state,
            classification=classification,
            newly_disclosed=newly_disclosed,
            emotional_event=emotional_event,
            case=case,
            rag_hits=rag_hits,
        )
        messages = self._build_messages(state, trainee_utterance, case)

        if self.llm_client:
            response = await self._generate_with_llm(system_prompt, messages)
        else:
            response = self._generate_fallback(state, newly_disclosed, emotional_event_type=emotional_event)

        rag_sources = [
            {
                "content": shorten(h.content, width=400, placeholder="…"),
                "relevance": round(h.relevance, 3),
                "source": h.source,
                "source_url": getattr(h, "source_url", ""),
            }
            for h in rag_hits
        ]
        return response, rag_sources
    
    def _build_system_prompt(
        self,
        state: PatientState,
        classification: UtteranceClassification,
        newly_disclosed: List[str],
        emotional_event: Optional[str],
        case: Case,
        rag_hits: Optional[List] = None,
    ) -> str:
        """Character sheet, conversational rules, and this turn's constraints."""
        persona = case.persona
        interpersonal = state.interpersonal

        # Who the patient is
        occupation_clause = f", {persona.occupation}" if persona and persona.occupation else ""
        life_lines = []
        if persona and persona.support_system:
            life_lines.append(f"- People in your life: {persona.support_system}.")
        if persona and persona.sdoh_stressors:
            stressors = ", ".join(s.replace("_", " ") for s in persona.sdoh_stressors)
            life_lines.append(f"- Also weighing on you: {stressors}. These color how you react, but only bring them up if it fits.")
        life_section = "\n".join(life_lines) or "- An ordinary person with an ordinary life."

        temperament = []
        anxiety = persona.anxiety_baseline if persona else 0.3
        if anxiety >= 0.6:
            temperament.append("anxious; you tend to fear the worst")
        elif anxiety >= 0.4:
            temperament.append("worried, but holding it together")
        else:
            temperament.append("fairly calm")
        if persona and persona.defensiveness >= 0.5:
            temperament.append("you get defensive if you feel judged")
        if persona and persona.emotional_volatility >= 0.6:
            temperament.append("quick to get irritated if you feel brushed off")

        sensitive_section = ""
        if persona and persona.sensitive_topics:
            topics = ", ".join(t.replace("_", " ") for t in persona.sensitive_topics)
            sensitive_section = f"- Touchy subjects: {topics}. If these come up you get uncomfortable and may deflect.\n"

        lit = interpersonal.health_literacy
        if lit >= 0.7:
            voice = "articulate; you've read a little online and use a few medical words, sometimes slightly wrong"
        elif lit >= 0.4:
            voice = "everyday language; you describe what you feel, not medical terms"
        else:
            voice = "simple words; you struggle to describe what you feel and may need questions rephrased"

        exam_findings = case.physical_findings
        if exam_findings:
            exam_clause = ", consistent with your exam findings below."
            exam_section = (
                "\nEXAM FINDINGS (what an examiner would observe; you only notice what it feels like)\n"
                + "\n".join(f"- {f}" for f in exam_findings) + "\n"
            )
        else:
            exam_clause = "."
            exam_section = ""

        # This turn
        trust = interpersonal.trust
        if trust >= 0.7:
            trust_behavior = "you're comfortable with them and answer openly and specifically."
        elif trust >= 0.4:
            trust_behavior = "you're a little guarded; you answer what's asked but don't offer much beyond it."
        elif trust >= 0.2:
            trust_behavior = "you don't trust them much; short answers, little detail."
        else:
            trust_behavior = "you've had enough; you're holding back and thinking about leaving."

        if interpersonal.emotional_escalation:
            emotional_desc = "frustrated and upset"
        elif interpersonal.frustration > 0.5:
            emotional_desc = "getting annoyed"
        elif interpersonal.rapport_established:
            emotional_desc = "more at ease with this clinician"
        else:
            emotional_desc = "uneasy, waiting to see how this goes"

        emotional_instruction = ""
        if emotional_event == "escalation":
            emotional_instruction = (
                "\n- Something just pushed you over the edge: let the frustration show. You might say you"
                " feel dismissed or not listened to, or threaten to leave."
            )
        elif emotional_event == "rapport_established":
            emotional_instruction = (
                "\n- You've started to trust this clinician: you're warmer now and might share a bit"
                " more about what's worrying you."
            )
        elif emotional_event == "trust_breakdown":
            emotional_instruction = (
                "\n- Trust just broke down: be brief and evasive, and you may refuse to answer or change the subject."
            )

        disclosure_level = interpersonal.get_disclosure_level()
        if disclosure_level == DisclosureLevel.REFUSING:
            disclosure_instr = "barely at all. Be evasive or change the subject."
        elif disclosure_level == DisclosureLevel.MINIMAL:
            disclosure_instr = "very little. A few words, and don't volunteer anything."
        elif disclosure_level == DisclosureLevel.PARTIAL:
            disclosure_instr = "somewhat. Answer, but stay vague about details and timing."
        else:
            disclosure_instr = "fully. Answer clearly, with specifics."

        symptoms = {s.name: s for s in state.clinical.symptom_timeline}
        new = [symptoms[n] for n in newly_disclosed if n in symptoms]
        told = [
            symptoms[n] for n in sorted(state.clinical.disclosed_symptoms)
            if n in symptoms and n not in newly_disclosed
        ]
        held = [
            s for s in state.clinical.symptom_timeline
            if s.name not in state.clinical.disclosed_symptoms and s.name not in newly_disclosed
        ]

        def describe(items):
            return "; ".join(f"{s.layperson_description} ({s.onset})" for s in items)

        already_told = describe(told) if told else "nothing about your symptoms yet beyond why you came in."
        if new:
            new_this_turn = (
                f"You can now share, if it fits what they asked: {describe(new)}. "
                "Put it in your own words, and only the parts that answer the question."
            )
        else:
            new_this_turn = "Nothing new to share this turn."
        if held:
            withheld = (
                f"You are also experiencing these, but you're not ready to talk about them: {describe(held)}. "
                "Do not mention, hint at, confirm or deny any of these facts. Hedging does not permit"
                " disclosure: never add a symptom detail after 'maybe' or 'I don't know'. If asked"
                " directly, say 'I'm not ready to discuss that right now.' without confirming the"
                " symptom or adding details. Only facts explicitly allowed above may be shared."
            )
        else:
            withheld = "There's nothing else you're holding back."

        constraints = []
        if classification.question_type.value == "leading":
            constraints.append("That was a leading question; you might push back or not quite go along with it.")
        if classification.uses_jargon:
            constraints.append("They used medical jargon; ask what they mean or look confused.")
        if classification.repeats_question:
            constraints.append("They've already asked this; you might show mild annoyance.")
        if classification.empathy_level.value == "dismissive":
            constraints.append("They were dismissive; you feel less heard.")
        behavioral_section = "".join(f"- {c}\n" for c in constraints)

        return self.SYSTEM_PROMPT.format(
            patient_name=persona.name if persona else "the patient",
            patient_age=persona.age if persona else 50,
            patient_gender=persona.gender if persona and persona.gender != "unknown" else "gender unspecified",
            occupation_clause=occupation_clause,
            setting=(case.setting or "clinic").lower(),
            life_section=life_section,
            temperament="; ".join(temperament),
            sensitive_section=sensitive_section,
            voice=voice,
            chief_complaint=case.chief_complaint,
            exam_clause=exam_clause,
            exam_section=exam_section,
            trust_behavior=trust_behavior,
            emotional_state=emotional_desc,
            emotional_event_instruction=emotional_instruction,
            disclosure_instruction=disclosure_instr,
            already_told=already_told,
            new_this_turn=new_this_turn,
            withheld=withheld,
            behavioral_section=behavioral_section,
            rag_context_section=self._format_rag_context(rag_hits or []),
        )

    def _build_messages(self, state: PatientState, trainee_utterance: str, case: Case) -> List[dict]:
        """The whole encounter as chat turns: clinician = user, patient = assistant."""
        messages = [
            {"role": "user", "content": self.ENCOUNTER_START},
            {"role": "assistant", "content": case.chief_complaint},
        ]
        for m in state.conversation_history:
            role = "user" if m["role"] == "trainee" else "assistant"
            messages.append({"role": role, "content": m["content"]})
        messages.append({"role": "user", "content": trainee_utterance})
        return messages

    def _get_rag_hits(self, diagnosis: str, trainee_utterance: str) -> List:
        """Retrieve relevant chunks from the vector store. Returns [] on failure."""
        if self.retriever is None:
            return []
        try:
            import types
            query = f"{diagnosis} {trainee_utterance}"
            raw_hits = self.retriever.query_clinical(query, top_k=3)
            # query_clinical returns dicts; wrap as SimpleNamespace so the
            # rest of the generator can use attribute access (h.content etc.)
            return [types.SimpleNamespace(**h) for h in raw_hits]
        except Exception as e:
            print(f"[RAG] Context retrieval error: {e}")
            return []

    def _format_rag_context(self, hits: List) -> str:
        """Format RAG hits as a prompt section string."""
        if not hits:
            return ""
        lines = [f"- {h.content[:300].strip()}  [{h.source}]" for h in hits]
        return (
            f"\nRELEVANT CLINICAL LITERATURE (use only for authentic symptom phrasing):\n"
            + "\n".join(lines) + "\n"
        )
    
    async def _generate_with_llm(self, system_prompt: str, messages: List[dict]) -> str:
        """
        Generate response using LLM. Raises LLMUnavailableError on failure.

        Providers occasionally return an empty reply (seen with Gemini), so an
        empty one is retried once before giving up.
        """
        for _ in range(2):
            text = await self._request_reply(system_prompt, messages)
            if text:
                return text
        raise LLMUnavailableError("The model returned an empty reply.")

    async def _request_reply(self, system_prompt: str, messages: List[dict]) -> str:
        """One model call; returns the reply text, which may be empty."""
        try:
            if self.provider in ["ollama", "huggingface"]:
                response = await self.llm_client.chat_completions_create(
                    model=self.model,
                    messages=[{"role": "system", "content": system_prompt}] + messages,
                    temperature=0.7,
                    max_tokens=300,
                )
                text = response["message"]["content"]
            elif self.provider in ["openai", "llama_cpp"]:
                model_name = self.model or ("gpt-4o-mini" if self.provider == "openai" else "tinyllama")
                # Current free-tier models (Gemini Flash, gpt-oss) think before
                # answering and those tokens count against max_tokens, so a tight
                # cap returns an empty reply. Length is governed by the prompt.
                response = await create_chat_completion(
                    self.llm_client,
                    model=model_name,
                    messages=[{"role": "system", "content": system_prompt}] + messages,
                    temperature=0.7,
                    max_tokens=2048,
                )
                text = response.choices[0].message.content
            else:  # anthropic
                response = await self.llm_client.messages.create(
                    model=self.model or "claude-sonnet-5-5",
                    max_tokens=300,
                    system=system_prompt,
                    messages=messages,
                )
                text = response.content[0].text
        except LLMRateLimitedError:
            raise
        except Exception as e:
            print(f"LLM generation error: {e}")
            raise LLMUnavailableError(str(e)) from e
        return (text or "").strip()

    def _generate_fallback(
        self,
        state: PatientState,
        newly_disclosed: List[str],
        emotional_event_type: Optional[str],
    ) -> str:
        """Fallback generation without LLM"""
        if emotional_event_type == "escalation":
            return "Look, I'm trying to explain what's wrong with me, but I don't feel like you're really listening."
        
        if emotional_event_type == "trust_breakdown":
            return "I... I'd rather not say."
        
        if newly_disclosed:
            return f"Well, now that you mention it, I've also noticed some {newly_disclosed[0].replace('_', ' ')}."
        
        disclosure = state.interpersonal.get_disclosure_level() if hasattr(state, 'interpersonal') else DisclosureLevel.PARTIAL
        
        if disclosure == DisclosureLevel.REFUSING:
            return "I don't want to talk about that."
        elif disclosure == DisclosureLevel.MINIMAL:
            return "Maybe."
        elif disclosure == DisclosureLevel.PARTIAL:
            return "I guess so, I'm not really sure about the details."
        else:
            return "Yes, I can tell you more about that."
