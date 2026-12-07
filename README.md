# Counselling Practice App (Streamlit + SQLite + Gemini/OpenAI)

A web app where trainee counsellors practise with LLM-simulated clients and get supervisor-style
feedback. Built on top of the original `chat-bots` repo from assignment 3b

## Quick start

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # then put your GEMINI_API_KEY in .env
streamlit run app.py
```

You can also paste an API key into the sidebar instead of using `.env`. Choose **Offline demo** in the
sidebar to click through the whole flow without any key (it returns canned responses).

## Files

```
app.py        Streamlit UI: pages and navigation (st.session_state["page"])
db.py         SQLite schema, migrations and all queries (users, patients, sessions, messages, hints)
llm.py        One interface for Gemini (google-genai SDK), OpenAI, and an offline demo
prompts.py    Persona, client role-play, session-notes and supervisor prompts + scoring rubric
counseling.db Created automatically on first run
```

## New features in detail

1. **Difficulty levels.** When creating a client, choose Cooperative, Ambivalent, Resistant or Hostile. Each
   level adds its own block to the client's system prompt (how guarded they are, how soon they open up, how
   they react to mistakes). You can change an existing client's level from the patients list, which makes it
   easy to compare the same counsellor lines across levels.
2. **Crisis scenarios.** Three pre-written templates: thoughts of suicide, recent self-harm, and abuse at home.
   The *code* decides when the disclosure happens (e.g. on the counsellor's 4th response), so runs are
   repeatable; before then the client only shows subtle signs unless asked directly. Feedback for these
   sessions adds a scenario-specific **safety checklist** (e.g. asked directly about suicide, plan, means,
   intent, protective factors, safety plan, referral), each step marked done or missed with quoted evidence.
3. **Voice mode.** Turn it on in the sidebar. Record your turn with the microphone widget; it is transcribed
   (OpenAI Whisper, or Gemini) and saved as text, so notes and feedback work unchanged. The client's reply is
   spoken aloud (OpenAI TTS or Gemini TTS) in a voice chosen for that client when it was created. Typing still
   works as a fallback. Audio is not stored.
4. **Coach mode.** Turn it on in the sidebar. After each client reply, a smaller, faster model gives one tip
   (at most 25 words) on your last response, shown under it. **Ask the supervisor** answers a free-text
   question at any point. All hints are saved, and the final feedback says whether you acted on each one.
5. **Progress dashboard.** Built entirely from stored feedback, so it makes no model calls. It charts the seven
   skills across sessions, shows your latest overall score and change since your first session, picks your
   two weakest skills (average of the last 5 sessions) and suggests a practice set-up for each, which
   pre-fills the new-client form in one click.
6. **Rewind & retry.** Every response you've sent has a **Rewind to here** button. It sets that turn and
    everything after it aside (nothing is deleted) so you can try a different approach; earlier attempts are
    listed on the session and feedback pages for comparison. Feedback and notes use only the live conversation.

## Notes

- Default Gemini model is `gemini-3.5-flash`. Google retires models regularly, so if you get a
  "model not found" error, pick another model in the sidebar or set `GEMINI_MODEL` in `.env`.
- Voice mode needs Streamlit 1.40+, refer to .env to customize voice models
- Crisis role-play can trip a provider's safety filters. If a reply is blocked, the app says so and you can
  retry, rephrase, or switch models.
- This uses the current `google-genai` SDK.
- This is a training tool. Simulated clients are fictional, and the feedback is AI-generated and should not
  replace supervision by a qualified clinician.
