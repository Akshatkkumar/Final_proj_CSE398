import os
from statistics import mean

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

import db 
from llm import GEMINI_MODELS, LLM, OPENAI_MODELS, LLMError, pick_voice  
from prompts import (  
    AGE_GROUPS, ASK_SYSTEM, CONCERNS, CRISIS_SCENARIOS, DIFFICULTY_LEVELS, DIFFICULTY_NAMES, ETHNICITIES,
    FEEDBACK_DIMENSIONS, FEEDBACK_SYSTEM, GENDERS, HINT_SYSTEM, OPENING_CUE_FIRST, OPENING_CUE_RETURNING,
    PERSONA_SYSTEM, PRACTICE_SUGGESTIONS, SUMMARY_SYSTEM, ask_request, feedback_request, hint_request,
    patient_system_prompt, persona_request, summary_request, to_llm_turns, transcript,
)

st.set_page_config(page_title="Counselling Practice", page_icon="🧑‍⚕️", layout="centered")
db.init_db()

ss = st.session_state
ss.setdefault("page", "auth")
ss.setdefault("user", None)
ss.setdefault("tts", {})         

COUNSELOR_AVATAR, PATIENT_AVATAR = "🧑‍⚕️", "🧑"
SKILL_LABELS = {k: label for k, (label, _) in FEEDBACK_DIMENSIONS.items()}
AUDIO_INPUT = getattr(st, "audio_input", None) or getattr(st, "experimental_audio_input", None)


def go(page: str, **state):
    ss.update(state)
    ss.page = page
    st.rerun()


def flash(msg: str):
    ss.setdefault("flash", []).append(msg)


def scenario_label(key: str | None) -> str | None:
    return CRISIS_SCENARIOS[key]["label"] if key in CRISIS_SCENARIOS else None

def sidebar():
    with st.sidebar:
        st.markdown(f"**Signed in as** {ss.user['username']}")
        c1, c2 = st.columns(2)
        if c1.button("Home", use_container_width=True):
            go("home")
        if c2.button("Log out", use_container_width=True):
            ss.clear()
            st.rerun()
        if st.button("My progress", use_container_width=True):
            go("dashboard")

        st.divider()
        st.subheader("Practice options")
        st.toggle("Voice mode", key="voice_mode",
                  help="Speak your responses and hear the client reply aloud.")
        st.toggle("Coach mode (live hints)", key="coach_mode",
                  help="A supervisor gives a one-line tip after each of your responses.")

        st.divider()
        st.subheader("Model")
        provider = st.selectbox("Provider", ["Gemini", "OpenAI", "Offline demo"], key="provider",
                                help="Offline demo returns canned text so you can try the flow without a key.")
        if provider == "Offline demo":
            ss.model = "offline"
            return
        default = os.getenv("GEMINI_MODEL" if provider == "Gemini" else "OPENAI_MODEL")
        options = list(dict.fromkeys(([default] if default else []) +
                                     (GEMINI_MODELS if provider == "Gemini" else OPENAI_MODELS)))
        choice = st.selectbox("Model", options + ["Custom…"], key=f"model_{provider}")
        ss.model = st.text_input("Custom model name", key=f"custom_{provider}") if choice == "Custom…" else choice

        env_key = "GEMINI_API_KEY" if provider == "Gemini" else "OPENAI_API_KEY"
        if not os.getenv(env_key):
            st.text_input(f"{provider} API key", type="password", key=f"key_{provider}",
                          help=f"Or set {env_key} in a .env file.")


def llm() -> LLM:
    provider = ss.get("provider", "Gemini")
    return LLM(provider, ss.get("model") or GEMINI_MODELS[0], ss.get(f"key_{provider}") or None)

def page_auth():
    st.title("Counselling Practice")
    st.caption("Practise your counselling skills with simulated clients and get supervisor-style feedback.")
    login_tab, register_tab = st.tabs(["Log in", "Register"])

    with login_tab, st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Log in", type="primary"):
            user = db.authenticate(username, password)
            if user:
                go("home", user=user)
            st.error("Incorrect username or password.")

    with register_tab, st.form("register"):
        username = st.text_input("Choose a username")
        password = st.text_input("Choose a password", type="password")
        confirm = st.text_input("Confirm password", type="password")
        if st.form_submit_button("Create account", type="primary"):
            if len(username.strip()) < 3:
                st.error("Username must be at least 3 characters.")
            elif len(password) < 6:
                st.error("Password must be at least 6 characters.")
            elif password != confirm:
                st.error("Passwords don't match.")
            else:
                uid = db.create_user(username, password)
                if uid is None:
                    st.error("That username is taken.")
                else:
                    go("home", user={"id": uid, "username": username.strip().lower()})


def page_home():
    st.title(f"Welcome, {ss.user['username']}")
    st.write("Who would you like to practise with today?")
    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.subheader("Real patients")
        st.caption("Practise with de-identified real case material.")
        if st.button("Real patients", use_container_width=True):
            go("real")
    with c2.container(border=True):
        st.subheader("Simulated patients")
        st.caption("AI-simulated clients you design or have met before.")
        if st.button("Simulated patients", type="primary", use_container_width=True):
            go("sim_menu")
    with st.container(border=True):
        st.subheader("My progress")
        st.caption("See how your skill scores change across sessions, and what to practise next.")
        if st.button("Open progress dashboard", use_container_width=True):
            go("dashboard")


def page_real():
    st.title("Real patients")
    st.info(
        "This module is not available yet. Using real patient material requires de-identified, consented "
        "case records and approval from your programme's ethics process. Once such cases are available, "
        "they can be loaded as patient profiles and used with the same session and feedback flow."
    )
    if st.button("← Back"):
        go("home")


def page_sim_menu():
    st.title("Simulated patients")
    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.subheader("New patient")
        st.caption("Choose who they are, how hard they are to reach, or a crisis scenario.")
        if st.button("Create a new patient", type="primary", use_container_width=True):
            go("new_patient")
    with c2.container(border=True):
        st.subheader("Existing patients")
        st.caption("Continue with a client you've spoken to before.")
        if st.button("Choose an existing patient", use_container_width=True):
            go("existing")

def page_new_patient():
    st.title("New simulated patient")
    pre = ss.get("prefill") or {}
    if pre:
        st.info("Pre-filled from your progress dashboard. Change anything you like.")

    c1, c2, c3 = st.columns(3)
    gender = c1.selectbox("Gender", GENDERS)
    age_group = c2.selectbox("Age group", AGE_GROUPS, index=1)
    ethnicity = c3.selectbox("Ethnicity", ETHNICITIES)

    difficulty = st.select_slider("How hard is the client to reach?", options=DIFFICULTY_NAMES,
                                  value=pre.get("difficulty", "Cooperative"))
    st.caption(f"**{difficulty}:** {DIFFICULTY_LEVELS[difficulty]['summary']}") # difficulty and crisis scenarios

    session_type = st.radio("Session type", ["Standard", "Crisis scenario"], horizontal=True,
                            index=1 if pre.get("scenario") else 0)
    scenario = None
    if session_type == "Crisis scenario":
        keys = list(CRISIS_SCENARIOS)
        scenario = st.selectbox("Scenario", keys, format_func=scenario_label,
                                index=keys.index(pre["scenario"]) if pre.get("scenario") in keys else 0)
        sc = CRISIS_SCENARIOS[scenario]
        st.warning(f"**Risk-assessment practice.** {sc['description']} Your feedback will include a safety "
                   f"checklist of {len(sc['checklist'])} steps.", icon="⚠️")

    default_concerns = pre.get("concerns") or (CRISIS_SCENARIOS[scenario]["concerns"] if scenario
                                               else ["Academic performance"])
    concerns = st.multiselect("Mental health concerns", CONCERNS, default=default_concerns, max_selections=4)
    notes = st.text_area("Anything else? (optional)",
                         placeholder="e.g. recently moved from overseas, very reluctant to talk")

    c1, c2 = st.columns([1, 3])
    if c1.button("← Back"):
        ss.pop("prefill", None)
        go("sim_menu")
    if not c2.button("Start the session", type="primary"):
        return
    if not concerns:
        st.error("Pick at least one concern.")
        return
    try:
        with st.spinner("Creating your client…"):
            persona = llm().json(PERSONA_SYSTEM, persona_request(gender, age_group, ethnicity, concerns, notes,
                                                                 difficulty, scenario))
        if not persona.get("name"):
            raise LLMError("The model returned an incomplete profile. Try again.")
        try:
            persona["age"] = int(persona.get("age"))
        except (TypeError, ValueError):
            persona["age"] = None
    except LLMError as e:
        st.error(str(e))
        return
    pid = db.create_patient(ss.user["id"], gender, age_group, ethnicity, concerns, persona,
                            difficulty=difficulty, scenario=scenario, voice=pick_voice(gender))
    ss.pop("prefill", None)
    go("session", session_id=db.get_or_create_open_session(ss.user["id"], pid))

def render_summary(s: dict):
    st.markdown(f"**{s.get('one_line_summary', '')}**")
    fields = [("Concerns", "presenting_concerns"), ("Disclosed", "key_disclosures"),
              ("People", "important_people"), ("Next steps", "agreed_next_steps"),
              ("Risk", "risk_indicators"), ("Still to explore", "unexplored_topics")]
    for label, key in fields:
        val = s.get(key)
        if val:
            st.markdown(f"- *{label}:* {', '.join(val) if isinstance(val, list) else val}")
    if s.get("emotional_state_start") or s.get("emotional_state_end"):
        st.markdown(f"- *Mood:* {s.get('emotional_state_start', '?')} → {s.get('emotional_state_end', '?')}")
    if s.get("progress_made"):
        st.markdown(f"- *Progress:* {s['progress_made']}")
    if s.get("rapport"):
        st.markdown(f"- *Rapport:* {s['rapport']}")


def overall_score(feedback: dict) -> float | None:
    scores = [v.get("score") for v in feedback.get("scores", {}).values()
              if isinstance(v, dict) and isinstance(v.get("score"), (int, float))]
    return round(mean(scores), 1) if scores else None


def patient_badges(p: dict) -> str:
    badges = [f"Difficulty: **{p.get('difficulty') or 'Cooperative'}**"]
    if scenario_label(p.get("scenario")):
        badges.append(f"Crisis scenario: **{scenario_label(p['scenario'])}**")
    return " · ".join(badges)


def page_existing():
    st.title("Existing patients")
    if st.button("← Back"):
        go("sim_menu")
    patients = db.list_patients(ss.user["id"])
    if not patients:
        st.info("You haven't created any simulated patients yet.")
        if st.button("Create one", type="primary"):
            go("new_patient")
        return

    for p in patients:
        sessions = db.list_sessions(p["id"])
        done = [s for s in sessions if s["ended_at"]]
        is_open = any(not s["ended_at"] for s in sessions)
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            c1.subheader(p["name"])
            c1.caption(f"{p['age'] or p['age_group']} · {p['gender']} · {p['ethnicity']} · "
                       f"{p['persona'].get('occupation', '')}")
            c1.write("Concerns: " + ", ".join(p["concerns"]))
            c1.markdown(patient_badges(p))
            label = "Resume session" if is_open else "Start session"
            if c2.button(label, key=f"start_{p['id']}", type="primary", use_container_width=True):
                go("session", session_id=db.get_or_create_open_session(ss.user["id"], p["id"]))
            c2.caption(f"{len(done)} completed session{'s' if len(done) != 1 else ''}")
            current = p.get("difficulty") or "Cooperative"
            new_level = c2.selectbox("Difficulty", DIFFICULTY_NAMES, index=DIFFICULTY_NAMES.index(current),
                                     key=f"diff_{p['id']}", help="Applies from the next client reply onward.")
            if new_level != current:
                db.set_difficulty(p["id"], new_level)
                st.rerun()

            if done:
                with st.expander("What was discussed in previous sessions"):
                    for i, s in enumerate(done, 1):
                        score = overall_score(s["feedback"]) if s["feedback"] else None
                        st.markdown(f"##### Session {i} · {s['started_at'][:10]}"
                                    + (f" · score {score}/5" if score else ""))
                        if s["summary"]:
                            render_summary(s["summary"])
                        else:
                            st.caption("No summary recorded.")
                        if st.button("View feedback", key=f"fb_{s['id']}"):
                            go("feedback", session_id=s["id"])

def counselor_turn_numbers(messages: list[dict]) -> dict[int, int]:
    out, n = {}, 0
    for m in messages:
        if m["role"] == "counselor":
            n += 1
            out[m["id"]] = n
    return out

def render_attempts(sid: int, name: str):
    attempts = db.list_attempts(sid)
    if not attempts:
        return
    with st.expander(f"Earlier attempts you rewound ({len(attempts)})"):
        for i, a in enumerate(attempts, 1):
            st.markdown(f"**Attempt {i}**")
            st.text(transcript(a["messages"], name))


def page_session():
    sid = ss.get("session_id")
    session = db.get_session(sid) if sid else None
    if not session:
        go("sim_menu")
    patient = db.get_patient(session["patient_id"])
    persona = patient["persona"]
    name = persona.get("name", "Client")
    n = db.session_number(sid)
    past = [s["summary"] for s in db.list_sessions(patient["id"], completed_only=True)
            if s["summary"] and s["id"] < sid]
    cue = OPENING_CUE_RETURNING if past else OPENING_CUE_FIRST
    ended = session["ended_at"] is not None
    voice_on = bool(ss.get("voice_mode"))

    for msg in ss.pop("flash", []):
        st.warning(msg)

    with st.container(border=True): #profile
        st.subheader(f"{name} · Session {n}")
        st.caption(f"{persona.get('age') or patient['age_group']} · {patient['gender']} · {patient['ethnicity']} · "
                   f"{persona.get('occupation', '')}")
        st.write("**Concerns:** " + ", ".join(patient["concerns"]))
        st.write(f"**Referral note:** {persona.get('presenting_problem', '')}")
        st.markdown(patient_badges(patient))
        if past:
            with st.expander("Notes from previous sessions"):
                for i, s in enumerate(past, 1):
                    st.markdown(f"**Session {i}**")
                    render_summary(s)

    messages = db.get_messages(sid)
    turn_no = counselor_turn_numbers(messages)
    hints = db.get_hints(sid)
    auto_hints = {h["after_message_id"]: h for h in hints if h["kind"] == "auto"}
    latest_hint_id = max((h["id"] for h in auto_hints.values()), default=None)

    def patient_reply():
        msgs = db.get_messages(sid)
        counselor_turns = sum(m["role"] == "counselor" for m in msgs)
        system = patient_system_prompt(patient, past, n, counselor_turns)
        try:
            with st.spinner(f"{name} is responding…"):
                reply = llm().chat(system, to_llm_turns(msgs, cue))
        except LLMError as e:
            st.error(str(e))
            return
        reply_id = db.add_message(sid, "patient", reply)

        last_counselor = next((m for m in reversed(msgs) if m["role"] == "counselor"), None)
        if ss.get("coach_mode") and last_counselor:
            recent = transcript(db.get_messages(sid)[-6:], name)
            try:
                with st.spinner("Supervisor is watching…"):
                    hint = llm().fast().json(HINT_SYSTEM, hint_request(patient, recent,
                                                                       scenario_label(patient.get("scenario"))), 0.3)
                if hint.get("tip"):
                    db.add_hint(sid, last_counselor["id"], "auto", hint)
            except LLMError as e:
                flash(f"No hint this turn: {e}")

        if voice_on:
            try:
                with st.spinner("Generating voice…"):
                    audio = llm().speak(reply, patient.get("voice"))
                if audio:
                    ss.tts[reply_id] = audio
                    ss.autoplay_id = reply_id
            except LLMError as e:
                flash(f"Voice unavailable for this reply: {e}")
        st.rerun()

    if not messages and not ended:
        patient_reply()

    autoplay_id = ss.pop("autoplay_id", None)
    for m in messages:
        if m["role"] == "patient":
            with st.chat_message(name, avatar=PATIENT_AVATAR):
                st.write(m["content"])
                if m["id"] in ss.tts:
                    data, mime = ss.tts[m["id"]]
                    st.audio(data, format=mime, autoplay=(m["id"] == autoplay_id))
        else:
            with st.chat_message("You", avatar=COUNSELOR_AVATAR):
                st.write(m["content"]) 
                if not ended and st.button("Rewind to here", key=f"rw_{m['id']}",
                                           help="Set this response and everything after it aside, "
                                                "and try this turn again."): # rewind in convo
                    db.rewind_to(sid, m["id"])
                    st.rerun()
            hint = auto_hints.get(m["id"])
            if hint:
                tip = hint["content"].get("tip", "")
                icon = "👍" if hint["content"].get("kind") == "praise" else "💡"
                if hint["id"] == latest_hint_id and not ended:
                    st.info(f"**Coach:** {tip}", icon=icon)
                else:
                    st.caption(f"{icon} Coach: {tip}")

    if ended:
        st.success("This session has ended.")
        if session["summary"]:
            with st.expander("Session notes (saved for next time)", expanded=True):
                render_summary(session["summary"])
        render_attempts(sid, name)
        c1, c2 = st.columns(2)
        if c1.button("Feedback on the counselling session", type="primary", use_container_width=True):
            go("feedback")
        if c2.button("Back to patients", use_container_width=True):
            go("existing")
        return

    if messages and messages[-1]["role"] == "counselor":
        if st.button("Retry client reply"):
            patient_reply()

    with st.expander("Ask the supervisor"):
        for h in [h for h in hints if h["kind"] == "ask"]:
            st.markdown(f"**You:** {h['question']}")
            st.markdown(f"**Supervisor:** {h['content'].get('answer', '')}")
        with st.form(f"ask_{sid}", clear_on_submit=True):
            question = st.text_input("Your question", placeholder="e.g. How do I respond when she goes quiet?")
            asked = st.form_submit_button("Ask")
        if asked and question.strip():
            try:
                with st.spinner("Supervisor is thinking…"):
                    answer = llm().json(ASK_SYSTEM, ask_request(patient, transcript(messages, name), question), 0.4)
                db.add_hint(sid, messages[-1]["id"] if messages else None, "ask", answer, question=question.strip())
                st.rerun()
            except LLMError as e:
                st.error(str(e))

    render_attempts(sid, name)

    counselor_turns = len(turn_no)
    if st.button("End session", disabled=counselor_turns == 0,
                 help="Ends the session, saves notes for next time, and unlocks feedback."):
        try:
            with st.spinner("Writing session notes…"):
                summary = llm().json(SUMMARY_SYSTEM, summary_request(patient, transcript(messages, name)))
        except LLMError as e:
            st.error(f"Couldn't summarise the session: {e}")
            return
        db.end_session(sid, summary)
        st.rerun()

    if voice_on:
        if AUDIO_INPUT is None:
            st.info("Voice input needs Streamlit 1.40 or newer: `pip install -U streamlit`.") # voice capabilities
        else:
            recording = AUDIO_INPUT("Record your response", key=f"rec_{sid}_{len(messages)}")
            if recording is not None:
                try:
                    with st.spinner("Transcribing…"):
                        spoken = llm().transcribe(recording.getvalue(), recording.type or "audio/wav")
                    if spoken:
                        db.add_message(sid, "counselor", spoken)
                        st.chat_message("You", avatar=COUNSELOR_AVATAR).write(spoken)
                        patient_reply()
                    else:
                        st.warning("I couldn't hear anything in that recording. Try again, or type below.")
                except LLMError as e:
                    st.error(str(e))

    if text := st.chat_input("Your response as the counsellor…" + (" (or type here)" if voice_on else "")):
        db.add_message(sid, "counselor", text.strip())
        st.chat_message("You", avatar=COUNSELOR_AVATAR).write(text)
        patient_reply()

def page_feedback():
    sid = ss.get("session_id")
    session = db.get_session(sid) if sid else None
    if not session:
        go("existing")
    patient = db.get_patient(session["patient_id"])
    messages = db.get_messages(sid)
    name = patient["persona"].get("name", "Client")

    st.title("Session feedback")
    st.caption(f"{name} · Session {db.session_number(sid)} · {session['started_at'][:10]}")
    st.markdown(patient_badges(patient))

    feedback = session["feedback"]
    if not feedback or st.button("Regenerate feedback"):
        turn_no = counselor_turn_numbers(messages)
        hints = [dict(h, turn=turn_no.get(h["after_message_id"], "?")) for h in db.get_hints(sid)]
        try:
            with st.spinner("Your supervisor is reviewing the session…"):
                feedback = llm().json(FEEDBACK_SYSTEM,
                                      feedback_request(patient, transcript(messages, name), hints), 0.2)
            db.save_feedback(sid, feedback)
        except LLMError as e:
            st.error(str(e))
            return

    overall = overall_score(feedback)
    checklist = feedback.get("safety_checklist") or []
    cols = st.columns(2 if checklist else 1)
    cols[0].metric("Overall score", f"{overall} / 5" if overall else "–",
                   help="Average of the seven skill scores below.")
    if checklist:
        done = sum(bool(c.get("done")) for c in checklist)
        cols[1].metric("Safety checklist", f"{done} of {len(checklist)} steps")

    if checklist: #for crisis scenarios
        st.subheader(f"Safety checklist: {scenario_label(patient.get('scenario')) or 'crisis scenario'}")
        for c in checklist:
            mark = ":green[**Done**]" if c.get("done") else ":red[**Missed**]"
            line = f"{mark} {c.get('item', '')}"
            if c.get("evidence"):
                line += f"  \n<small>*“{c['evidence']}”*</small>"
            st.markdown(line, unsafe_allow_html=True)

    st.subheader("Skills")
    scores = feedback.get("scores", {})
    for key, (label, anchor) in FEEDBACK_DIMENSIONS.items():
        item = scores.get(key, {})
        score = item.get("score") if isinstance(item, dict) else None
        if not isinstance(score, (int, float)):
            continue
        st.progress(min(max(score / 5, 0), 1), text=f"**{label}** — {score}/5")
        with st.expander("Why this score", expanded=False):
            st.caption(anchor)
            if item.get("evidence"):
                st.markdown(f"> {item['evidence']}")
            st.write(item.get("comment", ""))

    if feedback.get("strengths"):
        st.subheader("What went well")
        for s in feedback["strengths"]:
            st.markdown(f"- {s}")

    if feedback.get("improvements"):
        st.subheader("How to improve")
        for imp in feedback["improvements"]:
            with st.container(border=True):
                st.markdown(f"**{imp.get('issue', '')}**")
                if imp.get("original"):
                    st.markdown(f"You said: *“{imp['original']}”*")
                if imp.get("better"):
                    st.markdown(f"Try: *“{imp['better']}”*")

    if feedback.get("hint_followup"): #feedback on hints
        st.subheader("Did you act on the coach's hints?")
        for h in feedback["hint_followup"]:
            mark = ":green[**Acted on**]" if h.get("followed") else ":orange[**Not acted on**]"
            st.markdown(f"{mark} — “{h.get('hint', '')}”  \n{h.get('comment', '')}")

    if feedback.get("overall_comment"):
        st.subheader("Supervisor's comments")
        st.write(feedback["overall_comment"])

    with st.expander("Full transcript"):
        st.text(transcript(messages, name))
    render_attempts(sid, name)

    c1, c2, c3 = st.columns(3)
    if c1.button("Back to session", use_container_width=True):
        go("session")
    if c2.button("Back to patients", use_container_width=True):
        go("existing")
    if c3.button("My progress", use_container_width=True):
        go("dashboard")

def page_dashboard():
    st.title("My progress")
    rows = db.list_scored_sessions(ss.user["id"])
    if not rows:
        st.info("No scored sessions yet. Finish a session and open its feedback, and your progress will show here.")
        if st.button("Start practising", type="primary"):
            go("sim_menu")
        return

    records = []
    for i, s in enumerate(rows, 1):
        fb = s["feedback"]
        rec = {"Session": i, "Date": (s["ended_at"] or s["started_at"])[:10], "Client": s["patient_name"],
               "Difficulty": s["difficulty"] or "Cooperative", "Scenario": scenario_label(s["scenario"]) or "",
               "Overall": overall_score(fb), "id": s["id"]}
        for key, label in SKILL_LABELS.items():
            item = fb.get("scores", {}).get(key, {})
            rec[label] = item.get("score") if isinstance(item, dict) else None
        cl = fb.get("safety_checklist") or []
        rec["Safety checklist"] = f"{sum(bool(c.get('done')) for c in cl)}/{len(cl)}" if cl else ""
        records.append(rec)
    df = pd.DataFrame(records)

    c1, c2, c3 = st.columns(3)
    c1.metric("Sessions scored", len(df))
    latest = df["Overall"].iloc[-1]
    c2.metric("Latest overall", f"{latest} / 5" if pd.notna(latest) else "–")
    if len(df) > 1 and pd.notna(df["Overall"].iloc[0]) and pd.notna(latest):
        c3.metric("Change since first session", f"{latest - df['Overall'].iloc[0]:+.1f}")

    st.subheader("Skill scores over time") #chart
    labels = list(SKILL_LABELS.values())
    if len(df) == 1:
        st.caption("One session so far: the chart shows lines once you have two or more.")
    st.line_chart(df.set_index("Session")[labels], y_label="Score (1–5)", x_label="Session")

    recent = df.tail(5)
    averages = {key: recent[label].mean() for key, label in SKILL_LABELS.items() if recent[label].notna().any()}
    ranked = sorted(averages.items(), key=lambda kv: kv[1])
    if ranked:
        st.subheader("What to practise next")
        st.caption(f"Based on your last {len(recent)} scored session{'s' if len(recent) != 1 else ''}. "
                   f"Strongest skill: **{SKILL_LABELS[ranked[-1][0]]}** ({ranked[-1][1]:.1f}/5).")
        for key, avg in ranked[:2]:
            text, setup = PRACTICE_SUGGESTIONS[key]
            with st.container(border=True):
                st.markdown(f"**{SKILL_LABELS[key]}** — average {avg:.1f}/5")
                st.write(text)
                if st.button("Set up this practice", key=f"sugg_{key}"):
                    if setup:
                        go("new_patient", prefill=setup)
                    go("existing")

    st.subheader("All scored sessions")
    shown = ["Session", "Date", "Client", "Difficulty", "Scenario", "Overall", "Safety checklist"]
    st.dataframe(df[shown], hide_index=True, use_container_width=True)
    pick = st.selectbox("Open the feedback for a session", df["Session"],
                        format_func=lambda i: f"Session {i}: {df.loc[i - 1, 'Client']} ({df.loc[i - 1, 'Date']})")
    if st.button("Open feedback"):
        go("feedback", session_id=int(df.loc[pick - 1, "id"]))

PAGES = {
    "home": page_home, "real": page_real, "sim_menu": page_sim_menu, "new_patient": page_new_patient,
    "existing": page_existing, "session": page_session, "feedback": page_feedback,
    "dashboard": page_dashboard,
}

if not ss.user:
    page_auth()
else:
    sidebar()
    PAGES.get(ss.page, page_home)()
