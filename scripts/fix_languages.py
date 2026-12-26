from pathlib import Path
def patch(path, pairs):
    p = Path(path)
    t = p.read_text(encoding="utf-8-sig")
    for old, new in pairs:
        if new not in t:
            assert old in t, (path, old)
            t = t.replace(old, new, 1)
    p.write_text(t, encoding="utf-8")
field = "    memory: list[str] = Field(default_factory=list, max_length=30)\n"
start = '            messages = [{"role": "system", "content": system}]'
patch("backend/app/agent.py", [
    (field, field + '    lang: Literal["en-IN", "hi-IN", "te-IN", "ta-IN", "kn-IN"] = "en-IN"\n'),
    (start, '''            language = {"hi-IN": "Hindi", "te-IN": "Telugu", "ta-IN": "Tamil", "kn-IN": "Kannada"}.get(chat.lang)
            if language:
                system += f"\\nThe user selected {language}. Write every reply in {language} script, even if they type in English. Keep dish and restaurant names in English."
''' + start)])
patch("frontend/src/Genie.tsx", [
    ("...state.current }),", "...state.current, lang }),"),
    ("if (spoken) { const speech = new SpeechSynthesisUtterance(event.reply); speech.lang = lang; speechSynthesis.speak(speech); }",
     '''if (spoken || lang !== "en-IN") {
              const speech = new SpeechSynthesisUtterance(event.reply);
              speech.lang = lang;
              const voice = speechSynthesis.getVoices().find(v => v.lang.replace("_", "-") === lang);
              if (voice) speech.voice = voice;
              if (voice || lang === "en-IN") speechSynthesis.speak(speech);
              else setSteps(s => [...s, "no voice for this language in this browser, try Edge"]);
            }''')])
print("LANGUAGES FIXED")
