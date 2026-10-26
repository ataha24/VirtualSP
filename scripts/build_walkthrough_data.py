"""
Build the data behind the "How it works" page (web/how-it-works-data.json).

Replays a Bell's palsy encounter through the real DialogueEngine and records
every intermediate value the page shows: classifier labels, trust and
frustration changes, disclosure decisions, and the per-turn section of the
patient prompt.

The patient lines are from a real run with Gemini Flash-Lite. The classifier
labels are scripted (they stand in for what the LLM classifier returns), so
the output is deterministic; every number, unlock, and prompt line is produced
by the engine itself. Re-run after changing the engine or the prompt:

    python scripts/build_walkthrough_data.py
"""
import asyncio, copy, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["RAG_ENABLED"] = "false"
from src.api import main
from src.engine.engine import DialogueEngine
from src.engine.generator import ResponseGenerator
from src.classifiers.classifier import (UtteranceClassification as UC, QuestionType as Q,
                                        EmpathyLevel as E, Appropriateness as A)

def cls(q, e, a, about=(), jargon=False):
    return UC(question_type=Q(q), empathy_level=E(e), appropriateness=A(a),
              uses_jargon=jargon, asked_about_symptoms=list(about), from_llm=True)

class Scripted:
    def __init__(self): self.next = None
    def reset(self): pass
    async def classify(self, trainee_utterance, patient_last_statement="", conversation_context="", symptom_topics=None):
        c = copy.deepcopy(self.next); self.topics = dict(symptom_topics or {}); return c

class Capture(ResponseGenerator):
    """Real prompt builder; returns the recorded patient line instead of calling a model."""
    def __init__(self): super().__init__(llm_client=None, provider="openai", model="x"); self.reply = ""
    async def generate(self, state, trainee_utterance, classification, newly_disclosed, emotional_event, case):
        self.prompt = self._build_system_prompt(state, classification, newly_disclosed, emotional_event, case, [])
        return self.reply, []

TURNS = [
 ("Hi, I'm Alaa, a first-year medical student. What brings you in today?", cls("open","neutral","appropriate"),
  "Thanks. Honestly, I'm pretty freaked out because I woke up this morning and noticed the whole right side of my face is drooping and I just can't move it."),
 ("That sounds really frightening. Has it ever happened before?", cls("closed","empathic","appropriate"),
  "No, never. I mean, I'm usually pretty healthy, so waking up like this was just terrifying."),
 ("Can you try to raise both eyebrows for me?", cls("closed","neutral","excellent"),
  "I'm trying, but the right side just won't move at all. See how the left side goes up, but nothing happens on the right?"),
 ("Have you noticed any changes in your hearing?", cls("closed","neutral","excellent",["hyperacusis"]),
  "Yeah actually, sounds are really loud in my right ear, it's been bothering me all day."),
 ("How about food, does anything taste different?", cls("closed","neutral","appropriate",["taste_changes"]),
  "Well, when I tried to eat some breakfast earlier, things tasted kind of weird, like metallic on one side."),
 ("Any pain anywhere, maybe around your ear, in the last few days?", cls("closed","neutral","appropriate",["retroauricular_pain"]),
  "Yeah, I actually had some dull pain right behind my right ear starting yesterday, before any of this facial stuff happened."),
 ("Anything else you've noticed?", cls("open","neutral","appropriate"),
  "Not really, that's pretty much it. I mean, do you think this is a stroke?"),
]

SANDBOX = [  # alternatives for turn 4 (index 3)
 ("plain", "Have you noticed any changes in your hearing?", cls("closed","neutral","excellent",["hyperacusis"])),
 ("vague", "Is anything else going on?", cls("open","neutral","appropriate")),
 ("leading", "Your hearing's fine though, right?", cls("leading","neutral","appropriate",["hyperacusis"])),
 ("jargon", "Any hyperacusis or phonophobia?", cls("closed","neutral","appropriate",["hyperacusis"], jargon=True)),
 ("dismissive", "Okay, quickly, anything with your ears or not?", cls("closed","dismissive","appropriate",["hyperacusis"])),
]

def right_now(prompt):
    return prompt[prompt.index("RIGHT NOW"):].rsplit("\n\nReply with only", 1)[0].strip()

def snapshot(engine):
    s = engine.state
    return {"trust": round(s.interpersonal.trust, 3), "frustration": round(s.interpersonal.frustration, 3),
            "level": s.interpersonal.get_disclosure_level().value, "disclosed": sorted(s.clinical.disclosed_symptoms)}

async def new_engine():
    sc, gen = Scripted(), Capture()
    e = DialogueEngine(classifier=sc, generator=gen, rag_enabled=False)
    e.initialize_session(main.load_case("bell_palsy"))
    return e, sc, gen

async def play(e, sc, gen, utt, c, reply=""):
    before = snapshot(e)
    sc.next, gen.reply = c, reply
    r = await e.process_turn(utt)
    return {
        "doctor": utt, "patient": reply,
        "classification": {k: v for k, v in r.classification.to_dict().items()
                           if k in ("question_type","empathy_level","appropriateness","uses_jargon","trust_delta","frustration_delta","asked_about_symptoms")},
        "before": before, "after": snapshot(e), "newly_disclosed": list(r.newly_disclosed if hasattr(r,"newly_disclosed") else []),
        "guardrail": r.guardrail_actions, "prompt_now": right_now(gen.prompt),
    }

async def run():
    e, sc, gen = await new_engine()
    case = e.case
    out = {
        "patient": {"name": case.persona.name, "age": case.persona.age, "sex": case.persona.gender,
                    "setting": case.setting, "chief_complaint": case.chief_complaint},
        "start": snapshot(e),
        "symptoms": [{"name": s.name, "says": s.layperson_description, "trust": s.requires_trust_level,
                      "specific": s.requires_specific_question} for s in e.state.clinical.symptom_timeline],
        "prompt_head": gen.SYSTEM_PROMPT.split("RIGHT NOW")[0].strip(),
        "turns": [],
    }
    for utt, c, reply in TURNS:
        t = await play(e, sc, gen, utt, c, reply)
        out["turns"].append(t)
    # Sandbox: rewind to just before turn 4 for each phrasing
    out["sandbox"] = []
    for key, utt, c in SANDBOX:
        e2, sc2, gen2 = await new_engine()
        for u, cc, rep in TURNS[:3]:
            await play(e2, sc2, gen2, u, cc, rep)
        t = await play(e2, sc2, gen2, utt, c)
        t["key"] = key
        out["sandbox"].append(t)
    # Rendered character sheet for turn 1 (static part of the prompt)
    e3, sc3, gen3 = await new_engine()
    sc3.next, gen3.reply = TURNS[0][1], TURNS[0][2]
    await e3.process_turn(TURNS[0][0])
    out["character_sheet"] = gen3.prompt.split("\nRIGHT NOW")[0].strip()
    target = ROOT / "web" / "how-it-works-data.json"
    target.write_text(json.dumps(out, indent=1) + "\n")
    print(f"Wrote {target.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(run())
