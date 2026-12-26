import re
from pathlib import Path
p = Path("frontend/src/Genie.tsx")
t = p.read_text(encoding="utf-8-sig")
speaker = r'''const SCRIPTS: [RegExp, string][] = [[/[\u0C00-\u0C7F]/, "te-IN"], [/[\u0B80-\u0BFF]/, "ta-IN"], [/[\u0C80-\u0CFF]/, "kn-IN"], [/[\u0900-\u097F]/, "hi-IN"]];
speechSynthesis.getVoices(); // starts loading the voice list

// The language comes from the script of the reply. Returns a note when no voice exists.
function speak(text: string, spoken: boolean) {
  const found = SCRIPTS.find(([letters]) => letters.test(text))?.[1];
  if (!found && !spoken) return "";
  const speech = new SpeechSynthesisUtterance(text);
  speech.lang = found ?? "en-IN";
  const voices = speechSynthesis.getVoices();
  const voice = voices.find(v => v.lang.replace("_", "-") === speech.lang);
  if (voice) speech.voice = voice;
  else if (found && voices.length) return `This browser has no ${speech.lang} voice. Open the app in Microsoft Edge.`;
  speechSynthesis.speak(speech);
  return "";
}

'''
if "function speak(" not in t:
    pattern = r'(setLog\(\[\.\.\.messages, \{ role: "assistant", content: event\.reply \}\]\);).*?(\n          \}\n        \}\n      \})'
    call = '\n            const note = speak(event.reply, spoken);\n            if (note) setSteps(s => [...s, note]);'
    t, n = re.subn(pattern, lambda m: m[1] + call + m[2], t, flags=re.S)
    assert n == 1, "Genie.tsx not as expected"
    t = t.replace("export default function Genie", speaker + "export default function Genie", 1)
    p.write_text(t, encoding="utf-8")
print("VOICE FIXED")
