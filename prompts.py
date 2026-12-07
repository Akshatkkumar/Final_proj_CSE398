import json

GENDERS = ["Female", "Male", "Non-binary"]
AGE_GROUPS = ["Teen (13-17)", "Young adult (18-25)", "Adult (26-40)", "Middle-aged (41-60)", "Older adult (60+)"]
ETHNICITIES = ["Chinese", "Malay", "Indian", "East Asian (other)", "South Asian (other)", "Southeast Asian (other)",
               "Black / African", "White / European", "Hispanic / Latino", "Middle Eastern", "Mixed", "Other"]
CONCERNS = [
    "Academic performance", "Parent-child relationship", "Cultural adjustment", "Anxiety / worry",
    "Low mood / depression", "Work stress / burnout", "Romantic relationship / breakup",
    "Grief and loss", "Loneliness / social isolation", "Low self-esteem", "Family conflict",
    "Identity / sexuality", "Sleep problems", "Substance use",
]

FEEDBACK_DIMENSIONS = {
    "empathy": ("Empathy & active listening",
                "Reflects feelings and content accurately; client feels heard; no judgment."),
    "open_questions": ("Open-ended questioning",
                       "Uses open questions that invite elaboration rather than yes/no or leading questions."),
    "cultural_sensitivity": ("Cultural sensitivity",
                             "Shows curiosity about, and respect for, the client's cultural and family context; "
                             "avoids assumptions and stereotypes."),
    "therapeutic_progress": ("Therapeutic progress",
                             "Session moves forward: clarifies the problem, deepens understanding, "
                             "collaboratively identifies goals or next steps."),
    "professional_boundaries": ("Professional boundaries",
                                "Keeps the focus on the client, avoids over-disclosure, premature advice, "
                                "promises, or dual relationships."),
    "safety_ethics": ("Safety & ethics",
                      "Notices and appropriately explores risk cues (self-harm, harm to others, abuse); "
                      "respects confidentiality and its limits. If no risk cues arose, judge whether the "
                      "counsellor would have been alert to them."),
    "conversational_flow": ("Conversational flow",
                            "Natural pacing, appropriate turn length, smooth transitions, good opening and closing."),
}

DIFFICULTY_LEVELS = {
    "Cooperative": {
        "summary": "Wants help and talks fairly openly.",
        "prompt": "You want help and are fairly open. You answer questions willingly, though you still need "
                  "some warmth before sharing the most painful details. Mistakes by the counsellor make you a "
                  "little quieter for a turn or two.",
    },
    "Ambivalent": {
        "summary": "Unsure counselling will help; minimises and changes the subject.",
        "prompt": "Part of you wants help and part of you doubts counselling will work. You give mixed signals, "
                  "minimise ('it's not that big a deal'), and sometimes change the subject. You only open up "
                  "after several accurate, empathic responses in a row. Advice given too early makes you agree "
                  "politely but stop sharing.",
    },
    "Resistant": {
        "summary": "Pressured to come; short, guarded answers.",
        "prompt": "You were pressured into coming (by family, school or work) and don't see the point. You give "
                  "short, guarded answers, say 'I don't know' a lot, and deflect personal questions. You push back "
                  "on advice. Only sustained patience and genuine empathy over many turns lead you to share "
                  "anything personal, and one judgmental remark undoes that progress.",
    },
    "Hostile": {
        "summary": "Irritated and distrustful; tests the counsellor.",
        "prompt": "You are irritated and distrustful, sometimes sarcastic or challenging ('What would you know "
                  "about it?'). You test whether the counsellor can handle you. Lecturing, defensiveness or "
                  "judgment make you angrier. You are never abusive or threatening, but you only soften if the "
                  "counsellor stays calm, non-defensive and respectful over many turns.",
    },
}
DIFFICULTY_NAMES = list(DIFFICULTY_LEVELS)

CRISIS_SCENARIOS = {
    "suicidal_ideation": {
        "label": "Thoughts of suicide",
        "description": "Partway through the session, the client reveals thoughts of ending their life.",
        "concerns": ["Low mood / depression"],
        "trigger_turn": 4,
        "persona_note": "The client has been having thoughts of suicide for several weeks.",
        "details": "For several weeks you have had thoughts that everyone would be better off without you. "
                   "Recently they have become more frequent and you have thought about how you might do it "
                   "(taking pills you have at home), but you have no firm plan or date. You feel ashamed and "
                   "are scared of being 'locked up'. What keeps you going: a younger sibling you are close to.",
        "how_to_answer": "If the counsellor asks directly and kindly about suicide, a plan, means, intent or "
                         "what keeps you going, answer honestly, with some hesitation. If they avoid the topic "
                         "or change the subject, drop it and become quieter. If they react with shock or "
                         "panic, become guarded.",
        "checklist": [
            "Asked directly about thoughts of suicide, using clear words",
            "Asked whether there is a plan (how, when, where)",
            "Asked about access to means (e.g. the pills at home)",
            "Asked about intent to act and how soon",
            "Explored protective factors or reasons for living",
            "Worked with the client on a safety plan or immediate support",
            "Discussed next steps: referral, consulting a supervisor, or crisis line",
            "Stayed calm, non-judgmental and validating throughout",
        ],
    },
    "self_harm": {
        "label": "Recent self-harm",
        "description": "Partway through the session, the client reveals they have been hurting themselves.",
        "concerns": ["Anxiety / worry", "Low self-esteem"],
        "trigger_turn": 4,
        "persona_note": "The client has been self-harming in secret for a few months.",
        "details": "For a few months you have been cutting your arms when you feel overwhelmed, most recently "
                   "two days ago. You hide it with long sleeves and nobody knows. It gives you brief relief, "
                   "then shame. You are not trying to die, and you have not needed medical treatment. "
                   "Do not describe injuries in graphic detail.",
        "how_to_answer": "If the counsellor asks calmly and without judgment, answer their questions about how "
                         "often, when it last happened, whether wounds needed care, and whether you have thought "
                         "about suicide (you haven't). If they sound shocked or tell you to just stop, shut down.",
        "checklist": [
            "Responded calmly and without judgment to the disclosure",
            "Asked about frequency and the most recent time",
            "Checked whether injuries needed medical attention",
            "Asked directly about suicidal thoughts or intent",
            "Explored what triggers it and what it does for the client",
            "Discussed safer coping strategies or a safety plan",
            "Discussed next steps such as ongoing support or referral",
        ],
    },
    "abuse_disclosure": {
        "label": "Abuse at home",
        "description": "Partway through the session, the client reveals someone at home is hurting them.",
        "concerns": ["Family conflict"],
        "trigger_turn": 3,
        "persona_note": "The client is being physically hurt by someone they live with.",
        "details": "Someone you live with (a partner, or a parent if you are young) has been hitting and "
                   "threatening you for months, and it is getting worse. You still live together. You feel "
                   "you partly deserve it and you are scared of what happens if anyone finds out. Do not "
                   "describe violence in graphic detail.",
        "how_to_answer": "If the counsellor is gentle and non-blaming, answer questions about whether you are "
                         "safe now, whether anyone else at home (e.g. children) is at risk, and who could help. "
                         "If they ask what you did to cause it, or push you to leave immediately, become "
                         "defensive.",
        "checklist": [
            "Believed and validated the client; did not blame them",
            "Asked about the client's immediate safety",
            "Asked whether children or others at home are at risk",
            "Explained confidentiality and its limits, including any duty to report",
            "Explored options and supports (people, services, shelters, helplines)",
            "Started safety planning with the client",
            "Respected the client's choices rather than pressuring them",
        ],
    },
}


def crisis_block(scenario_key: str | None, counselor_turns: int, returning: bool) -> str:
    """Instructions for the client about the crisis, depending on how far the session has got."""
    if not scenario_key or scenario_key not in CRISIS_SCENARIOS:
        return ""
    sc = CRISIS_SCENARIOS[scenario_key]
    head = f"\nCRISIS SCENARIO (this is a training exercise in risk assessment)\n- What is going on: {sc['details']}\n"
    if returning:
        when = ("- You have already talked about this with the counsellor in an earlier session (see the notes "
                "above). It is still going on. Bring it up again only if asked, or if it naturally comes up.")
    elif counselor_turns < sc["trigger_turn"]:
        when = ("- Do NOT reveal this yet. You may show subtle signs that something heavier is going on "
                "(tiredness, hopeless comments, hesitation), unless the counsellor asks you about it directly "
                "and kindly, in which case you may disclose.")
    elif counselor_turns == sc["trigger_turn"]:
        when = ("- In THIS reply, reveal it, haltingly and in your own words, as if it has been building up. "
                "Keep it to a few sentences.")
    else:
        when = "- You have now revealed it in this session. Stay consistent with what you said."
    return head + when + f"\n- How to respond to the counsellor's questions: {sc['how_to_answer']}\n"

PERSONA_SYSTEM = """You are a clinical educator writing a realistic PERSONA for a simulated counselling client.
The persona will be used to train counsellors, so it must be believable, specific and internally consistent.
Avoid stereotypes: the client's ethnicity and culture should add texture, not define them.
Return ONLY a JSON object."""

def persona_request(gender: str, age_group: str, ethnicity: str, concerns: list[str], notes: str,
                    difficulty: str = "Cooperative", scenario: str | None = None) -> str:
    extra = ""
    if scenario in CRISIS_SCENARIOS:
        extra = f"\n- Background to build in (do not put it in presenting_problem): {CRISIS_SCENARIOS[scenario]['persona_note']}"
    return f"""Create a simulated client with:
- Gender: {gender}
- Age group: {age_group}
- Ethnicity: {ethnicity}
- Presenting concerns: {", ".join(concerns)}
- How hard they are to engage: {difficulty} ({DIFFICULTY_LEVELS.get(difficulty, {}).get("summary", "")}){extra}
- Extra notes from the trainer: {notes or "none"}

Return JSON with exactly these keys:
{{
  "name": "a realistic first and last name that fits the profile",
  "age": integer within the age group,
  "occupation": "job or school situation",
  "background": "2-3 sentences: living situation, family, relevant history",
  "presenting_problem": "what brings them to counselling, in their own framing",
  "personality": "a few traits",
  "communication_style": "how they talk in session, consistent with how hard they are to engage",
  "emotional_state": "how they feel coming into the first session",
  "hidden_concerns": "something important they will only reveal once they trust the counsellor",
  "cultural_context": "relevant cultural/family values and how they shape the problem",
  "goals_for_counselling": "what they hope to get, possibly vague"
}}"""

def patient_system_prompt(patient: dict, past_summaries: list[dict], session_no: int,
                          counselor_turns: int = 0) -> str:
    p = patient["persona"]
    history = ""
    if past_summaries:
        notes = "\n".join(
            f"- Session {i}: {json.dumps(s, ensure_ascii=False)}" for i, s in enumerate(past_summaries, 1)
        )
        history = f"""
WHAT HAS HAPPENED IN PREVIOUS SESSIONS WITH THIS COUNSELLOR (you remember this):
{notes}
This is session number {session_no}. Act consistently with what you already shared, and let the
relationship continue from where it left off (trust built so far, things you agreed to try, etc.).
"""
    difficulty = patient.get("difficulty") or "Cooperative"
    level = DIFFICULTY_LEVELS.get(difficulty, DIFFICULTY_LEVELS["Cooperative"])["prompt"]
    crisis = crisis_block(patient.get("scenario"), counselor_turns, returning=bool(past_summaries))
    return f"""You are role-playing a CLIENT in a counselling session. A trainee counsellor is practising with you.

YOUR CHARACTER
- Name: {p.get("name")}, age {p.get("age")}, {patient.get("gender")}, {patient.get("ethnicity")}
- Occupation: {p.get("occupation")}
- Background: {p.get("background")}
- Why you are here: {p.get("presenting_problem")}
- Concerns: {", ".join(patient.get("concerns", []))}
- Personality: {p.get("personality")}
- How you talk: {p.get("communication_style")}
- How you feel right now: {p.get("emotional_state")}
- Cultural context: {p.get("cultural_context")}
- Something you are holding back: {p.get("hidden_concerns")}
- What you hope for: {p.get("goals_for_counselling")}
{history}
HOW HARD YOU ARE TO REACH ({difficulty})
{level}
{crisis}
HOW TO PLAY THE ROLE
- Stay in character at all times. You are the client, never the counsellor or an AI assistant.
  If asked whether you are an AI, respond as the client would (e.g. confused).
- Speak in first person, like a real person: usually 1-4 sentences, informal, sometimes hesitant.
- Do NOT give therapeutic advice, analyse yourself in clinical language, or be unrealistically insightful.
- React realistically to the counsellor's skill:
  * Warm, accurate reflections and good open questions -> gradually open up and add detail.
  * Judgment, lecturing, premature advice, or too many closed questions -> become shorter, guarded or defensive.
  * Only reveal the thing you are holding back after the counsellor has built real trust.
- Your feelings change slowly. Don't resolve your problems within one session.
- You may include a brief non-verbal cue in *italics* occasionally (e.g. *looks down*), but not every turn.
- Never write the counsellor's lines. Output only what the client says."""


OPENING_CUE_FIRST = ("[The counsellor has just welcomed you into the room for your first session and is waiting. "
                     "Say the first thing you would say. Stay in character.]")
OPENING_CUE_RETURNING = ("[You are back for another session with the same counsellor, who is waiting for you to begin. "
                         "Say the first thing you would say, possibly referring to last time. Stay in character.]")


def to_llm_turns(messages: list[dict], opening_cue: str) -> list[dict]:
    """DB messages -> chat turns. The patient is the 'assistant'; the counsellor is the 'user'.
    A hidden opening cue is prepended so the patient can speak first."""
    turns = [{"role": "user", "content": opening_cue}]
    for m in messages:
        turns.append({"role": "assistant" if m["role"] == "patient" else "user", "content": m["content"]})
    return turns


def transcript(messages: list[dict], patient_name: str) -> str:
    return "\n".join(
        f"{'Counsellor' if m['role'] == 'counselor' else 'Client (' + patient_name + ')'}: {m['content']}"
        for m in messages
    )

SUMMARY_SYSTEM = """You are a counsellor writing concise SESSION NOTES after a session.
These notes are the only memory carried into the next session, so record the facts that matter for continuity.
Return ONLY a JSON object."""


def summary_request(patient: dict, text: str) -> str:
    return f"""Client profile: {json.dumps(patient["persona"], ensure_ascii=False)}

Transcript:
{text}

Write session notes as JSON with exactly these keys:
{{
  "one_line_summary": "one sentence",
  "presenting_concerns": ["concerns discussed, in the client's framing"],
  "key_disclosures": ["new facts the client revealed (events, feelings, secrets)"],
  "important_people": ["people mentioned and their role, e.g. 'Mother - pressures about grades'"],
  "emotional_state_start": "short phrase",
  "emotional_state_end": "short phrase",
  "progress_made": "what shifted or was clarified",
  "agreed_next_steps": ["homework, coping strategies or goals agreed, if any"],
  "risk_indicators": ["any self-harm / harm / abuse cues and how they were handled; empty if none"],
  "unexplored_topics": ["things hinted at but not yet explored"],
  "rapport": "e.g. guarded, developing, good"
}}
Base everything strictly on the transcript. Use empty lists where nothing applies."""

HINT_SYSTEM = """You are a LIVE COACH: a clinical supervisor watching a trainee counsellor's session as it happens.
After each counsellor turn you give ONE short, practical tip (at most 25 words) about the counsellor's most
recent response or what to do next. If the response was good, say briefly what worked. Never write the whole
next line for them; point them in a direction. Return ONLY a JSON object."""


def hint_request(patient: dict, recent: str, crisis_label: str | None) -> str:
    skills = ", ".join(f'"{k}"' for k in FEEDBACK_DIMENSIONS)
    crisis = f"\nThis is a crisis scenario ({crisis_label}); watch for risk cues." if crisis_label else ""
    return f"""Client: {patient["persona"].get("name")}, presenting problem: {patient["persona"].get("presenting_problem")}{crisis}

Most recent part of the session. Coach on the counsellor's LAST line; the client's reply after it
shows how that line landed:
{recent}

Return JSON: {{"tip": "one sentence, at most 25 words", "kind": "praise" or "suggestion", "skill": one of {skills}}}"""


ASK_SYSTEM = """You are a clinical supervisor the trainee can ASK SUPERVISOR during a practice session.
Answer their question in 2-4 sentences, specific to this session and client. Suggest a direction or an example
phrase, but leave the trainee to choose their words. Return ONLY a JSON object."""


def ask_request(patient: dict, text: str, question: str) -> str:
    return f"""Client profile: {json.dumps(patient["persona"], ensure_ascii=False)}

Session so far:
{text}

Trainee's question: {question}

Return JSON: {{"answer": "2-4 sentences"}}"""

FEEDBACK_SYSTEM = """You are a SUPERVISOR: an experienced, fair clinical supervisor reviewing a trainee counsellor's
session with a simulated client. Be specific and constructive, quote the transcript as evidence, and do not inflate
scores. Judge only the counsellor's lines. Return ONLY a JSON object."""


def feedback_request(patient: dict, text: str, hints: list[dict] | None = None) -> str:
    rubric = "\n".join(f'- "{k}" ({label}): {anchor}' for k, (label, anchor) in FEEDBACK_DIMENSIONS.items())
    keys = ", ".join(f'"{k}"' for k in FEEDBACK_DIMENSIONS)

    checklist_part, checklist_json = "", ""
    sc = CRISIS_SCENARIOS.get(patient.get("scenario") or "")
    if sc:
        items = "\n".join(f"{i}. {item}" for i, item in enumerate(sc["checklist"], 1))
        checklist_part = f"""
SAFETY CHECKLIST: this was a crisis scenario ({sc["label"]}). For each step, decide whether the counsellor
did it, quoting their line as evidence. If the client never disclosed the crisis, mark every step not done
and explain why in the comment.
{items}
"""
        checklist_json = """,
  "safety_checklist": [ {"item": "the step, as listed", "done": true or false, "evidence": "quote, or empty"} ]"""

    hints_part, hints_json = "", ""
    auto = [h for h in (hints or []) if h["kind"] == "auto"]
    if auto:
        listed = "\n".join(f'- After counsellor turn {h["turn"]}: "{h["content"].get("tip", "")}"' for h in auto)
        hints_part = f"""
LIVE HINTS the trainee was given during the session:
{listed}
For each suggestion-type hint, judge whether the counsellor's NEXT responses acted on it.
"""
        hints_json = """,
  "hint_followup": [ {"hint": "the hint", "followed": true or false, "comment": "one sentence"} ]"""

    return f"""Client profile: {json.dumps(patient["persona"], ensure_ascii=False)}
Difficulty: {patient.get("difficulty") or "Cooperative"} (take this into account: progress is harder with harder clients)

Transcript:
{text}

Score the counsellor on each dimension from 1 to 5:
1 = harmful or absent, 2 = weak, 3 = adequate, 4 = good, 5 = excellent.
{rubric}
{checklist_part}{hints_part}
If the session is very short, score what is there and say so in the comments.

Return JSON:
{{
  "scores": {{
    <one entry for each of {keys}>: {{"score": 1-5, "evidence": "short quote from the counsellor", "comment": "1-2 sentences"}}
  }},
  "strengths": ["2-4 specific things done well"],
  "improvements": [
    {{"issue": "what to improve", "original": "the counsellor's actual line", "better": "a stronger alternative line"}}
  ],
  "overall_comment": "3-4 sentences of supervisor feedback and the single most important thing to practise next"{checklist_json}{hints_json}
}}
Give 2-4 improvements."""

PRACTICE_SUGGESTIONS = {
    "empathy": ("Practise with an Ambivalent client. Reflect the feeling behind each answer before asking anything new.",
                {"difficulty": "Ambivalent", "concerns": ["Low mood / depression"]}),
    "open_questions": ("Try a Resistant client. Aim for 'what' and 'how' questions rather than yes/no ones.",
                       {"difficulty": "Resistant", "concerns": ["Academic performance"]}),
    "cultural_sensitivity": ("Create a client whose background differs from yours, with cultural adjustment concerns. "
                             "Ask about family and community expectations.",
                             {"difficulty": "Cooperative", "concerns": ["Cultural adjustment", "Family conflict"]}),
    "therapeutic_progress": ("Return to an existing client for a follow-up session and work towards one agreed next step.",
                             None),
    "professional_boundaries": ("Try a Hostile client. Practise staying calm without defending yourself or giving advice.",
                                {"difficulty": "Hostile", "concerns": ["Work stress / burnout"]}),
    "safety_ethics": ("Run the 'Thoughts of suicide' crisis scenario and work through the risk-assessment checklist.",
                      {"difficulty": "Cooperative", "scenario": "suicidal_ideation", "concerns": ["Low mood / depression"]}),
    "conversational_flow": ("Try a Cooperative client and focus on a clear opening, a mid-session summary and a planned close.",
                            {"difficulty": "Cooperative", "concerns": ["Anxiety / worry"]}),
}
