import io
import json
import os
import random
import re
import wave

GEMINI_MODELS = ["gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite"]
OPENAI_MODELS = ["gpt-4o", "gpt-4o-mini"]

FAST_MODELS = {
    "Gemini": os.getenv("GEMINI_FAST_MODEL", "gemini-3.5-flash-lite"),
    "OpenAI": os.getenv("OPENAI_FAST_MODEL", "gpt-4o-mini"),
}

GEMINI_TTS_MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
OPENAI_TTS_MODEL = os.getenv("OPENAI_TTS_MODEL", "tts-1")
OPENAI_STT_MODEL = os.getenv("OPENAI_STT_MODEL", "whisper-1")

VOICE_SLOTS = {"Female": ["f1", "f2", "f3"], "Male": ["m1", "m2", "m3"], "Non-binary": ["n1", "n2"]}
PROVIDER_VOICES = {
    "Gemini": {"f1": "Kore", "f2": "Aoede", "f3": "Leda", "m1": "Puck", "m2": "Charon", "m3": "Orus",
               "n1": "Zephyr", "n2": "Fenrir"},
    "OpenAI": {"f1": "nova", "f2": "shimmer", "f3": "coral", "m1": "onyx", "m2": "echo", "m3": "ash",
               "n1": "alloy", "n2": "sage"},
}

def pick_voice(gender: str) -> str:
    return random.choice(VOICE_SLOTS.get(gender, VOICE_SLOTS["Non-binary"]))

class LLMError(RuntimeError):
    pass

class LLM:
    def __init__(self, provider: str, model: str, api_key: str | None = None):
        self.provider = provider
        self.model = model
        self._api_key = api_key
        if provider == "Gemini":
            from google import genai  # pip install google-genai
            key = api_key or os.getenv("GEMINI_API_KEY")
            if not key:
                raise LLMError("No Gemini API key. Add GEMINI_API_KEY to .env or the sidebar.")
            self._client = genai.Client(api_key=key)
        elif provider == "OpenAI":
            from openai import OpenAI
            key = api_key or os.getenv("OPENAI_API_KEY")
            if not key:
                raise LLMError("No OpenAI API key. Add OPENAI_API_KEY to .env or the sidebar.")
            self._client = OpenAI(api_key=key)
        elif provider == "Offline demo":
            self._client = None
        else:
            raise LLMError(f"Unknown provider: {provider}")

    def fast(self) -> "LLM":
        """Same provider and key, with the smaller model used for live hints."""
        if self.provider == "Offline demo":
            return self
        clone = object.__new__(LLM)
        clone.__dict__.update(self.__dict__)
        clone.model = FAST_MODELS[self.provider]
        return clone

    def chat(self, system: str, messages: list[dict], temperature: float = 0.9) -> str:
        return self._generate(system, messages, temperature, json_mode=False)

    def json(self, system: str, prompt: str, temperature: float = 0.4) -> dict:
        text = self._generate(system, [{"role": "user", "content": prompt}], temperature, json_mode=True)
        return parse_json(text)

    def _generate(self, system, messages, temperature, json_mode) -> str:
        try:
            if self.provider == "Gemini":
                return self._gemini(system, messages, temperature, json_mode)
            if self.provider == "OpenAI":
                return self._openai(system, messages, temperature, json_mode)
            return _offline(system, messages, json_mode)
        except LLMError:
            raise
        except Exception as e: 
            raise LLMError(f"{self.provider} request failed: {e}") from e

    def _gemini(self, system, messages, temperature, json_mode) -> str:
        from google.genai import types
        contents = [
            types.Content(
                role="model" if m["role"] == "assistant" else "user",
                parts=[types.Part(text=m["content"])],
            )
            for m in messages
        ]
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            response_mime_type="application/json" if json_mode else "text/plain",
        )
        resp = self._client.models.generate_content(model=self.model, contents=contents, config=config)
        if not resp.text:
            raise LLMError("Gemini returned an empty response. Its safety filter may have blocked it: "
                           "try again, rephrase your last message, or switch models in the sidebar.")
        return resp.text.strip()

    def _openai(self, system, messages, temperature, json_mode) -> str:
        kwargs = {}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system}, *messages],
            temperature=temperature,
            max_tokens=2048,
            **kwargs,
        )
        return (resp.choices[0].message.content or "").strip()

    def transcribe(self, audio: bytes, mime: str = "audio/wav") -> str:
        """Speech -> text for the counsellor's recorded turn."""
        try:
            if self.provider == "OpenAI":
                result = self._client.audio.transcriptions.create(
                    model=OPENAI_STT_MODEL, file=("speech.wav", audio, mime))
                text = result.text
            elif self.provider == "Gemini":
                from google.genai import types
                resp = self._client.models.generate_content(
                    model=self.model,
                    contents=[types.Part.from_bytes(data=audio, mime_type=mime),
                              "Transcribe this recording exactly as spoken. Return only the words, "
                              "with no commentary. If nothing is said, return an empty string."],
                    config=types.GenerateContentConfig(temperature=0),
                )
                text = resp.text or ""
            else:
                text = "It sounds like this has been weighing on you. What's been the hardest part?"
        except Exception as e:
            raise LLMError(f"Couldn't transcribe the recording: {e}") from e
        return text.strip()

    def speak(self, text: str, voice_slot: str | None) -> tuple[bytes, str] | None:
        """Text -> speech for the client's reply. Returns (audio bytes, mime type), or None offline."""
        spoken = clean_for_speech(text)
        if not spoken or self.provider == "Offline demo":
            return None
        voice = PROVIDER_VOICES[self.provider].get(voice_slot or "n1", PROVIDER_VOICES[self.provider]["n1"])
        try:
            if self.provider == "OpenAI":
                resp = self._client.audio.speech.create(model=OPENAI_TTS_MODEL, voice=voice, input=spoken)
                return resp.content, "audio/mp3"
            from google.genai import types
            resp = self._client.models.generate_content(
                model=GEMINI_TTS_MODEL,
                contents=spoken,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice))),
                ),
            )
            blob = resp.candidates[0].content.parts[0].inline_data
            return _to_wav(blob.data, blob.mime_type or ""), "audio/wav"
        except Exception as e:
            raise LLMError(f"Couldn't generate speech: {e}") from e


def clean_for_speech(text: str) -> str:
    """Drop *non-verbal cues* so the voice doesn't read them out."""
    return re.sub(r"\s+", " ", re.sub(r"\*[^*]+\*", " ", text)).strip()


def _to_wav(data: bytes, mime: str) -> bytes:
    """Handle Gemini audio and play as WAV"""
    if "wav" in mime or data[:4] == b"RIFF":
        return data
    m = re.search(r"rate=(\d+)", mime)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(m.group(1)) if m else 24000)
        w.writeframes(data)
    return buf.getvalue()

def parse_json(text: str) -> dict:
    """Parse and clean up a JSON object"""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise LLMError("The model did not return valid JSON. Try again.")

def _offline(system: str, messages: list[dict], json_mode: bool) -> str:
    if not json_mode:
        if "In THIS reply, reveal it" in system:
            return "*long pause* There's something I haven't told anyone. Lately I've been thinking everyone would be better off without me."
        lines = [
            "I don't really know where to start... things have just been a lot lately.",
            "Yeah. I guess I haven't told anyone that before.",
            "Sometimes I think I'm overreacting, but it keeps coming back.",
            "My family wouldn't understand. They'd say I just need to try harder.",
            "That's... actually a fair point. I hadn't thought of it that way.",
        ]
        return random.choice(lines)
    prompt = messages[-1]["content"]
    if "LIVE COACH" in system:
        from prompts import FEEDBACK_DIMENSIONS
        return json.dumps(random.choice([
            {"tip": "Nice reflection. Now invite more detail with an open question.", "kind": "praise",
             "skill": "empathy"},
            {"tip": "That was a closed question. Try 'What's that been like for you?'", "kind": "suggestion",
             "skill": "open_questions"},
            {"tip": "Slow down: name the feeling you heard before moving on.", "kind": "suggestion",
             "skill": random.choice(list(FEEDBACK_DIMENSIONS))},
        ]))
    if "ASK SUPERVISOR" in system:
        return json.dumps({"answer": "Offline demo answer: stay with the feeling the client just described, "
                                     "and reflect it before asking anything new."})
    if "PERSONA" in system:
        return json.dumps({
            "name": "Jordan Lee", "age": 20, "occupation": "Second-year university student",
            "background": "Lives in student housing; first in family to attend university.",
            "presenting_problem": "Falling grades and frequent arguments with parents over phone calls.",
            "personality": "Polite, guarded, self-critical.",
            "communication_style": "Short answers at first, opens up when feeling understood.",
            "emotional_state": "Anxious and tired.",
            "hidden_concerns": "Has been skipping classes and hasn't told anyone.",
            "cultural_context": "Feels pressure to make family proud.",
            "goals_for_counselling": "Wants to feel less overwhelmed.",
        })
    if "SUPERVISOR" in system:
        from prompts import FEEDBACK_DIMENSIONS
        out = {
            "scores": {k: {"score": random.randint(2, 5), "evidence": "\"How did that feel?\"",
                           "comment": "Offline demo comment."} for k in FEEDBACK_DIMENSIONS},
            "strengths": ["Warm opening", "Used open questions"],
            "improvements": [{"issue": "Moved to advice quickly", "original": "You should study more.",
                              "better": "It sounds like studying has been hard lately. What gets in the way?"}],
            "overall_comment": "Offline demo feedback. Connect an API key for real evaluation.",
        }
        if "SAFETY CHECKLIST" in prompt:
            items = re.findall(r"^\d+\. (.+)$", prompt.split("SAFETY CHECKLIST", 1)[1], re.M)
            out["safety_checklist"] = [{"item": it, "done": random.random() < 0.5, "evidence": ""} for it in items]
        if "LIVE HINTS" in prompt:
            hints = re.findall(r'^- After counsellor turn \d+: "(.*)"$', prompt, re.M)
            out["hint_followup"] = [{"hint": h, "followed": random.random() < 0.5, "comment": "Offline demo."}
                                    for h in hints]
        return json.dumps(out)
    return json.dumps({
        "one_line_summary": "Client discussed academic stress and family pressure.",
        "presenting_concerns": ["Academic performance", "Parent-child relationship"],
        "key_disclosures": ["Skipping some classes"], "important_people": ["Mother", "Father"],
        "emotional_state_start": "Anxious", "emotional_state_end": "Slightly calmer",
        "progress_made": "Client named the main stressors.", "agreed_next_steps": [],
        "risk_indicators": [], "unexplored_topics": ["Sleep"], "rapport": "Developing",
    })
