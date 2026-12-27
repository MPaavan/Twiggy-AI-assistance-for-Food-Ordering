import { useEffect, useRef, useState } from "react";
import { call } from "./services/api";
import Photo from "./Photo";
import { label } from "./Parts";

const SCRIPTS: [RegExp, string][] = [[/[\u0C00-\u0C7F]/, "te-IN"], [/[\u0B80-\u0BFF]/, "ta-IN"], [/[\u0C80-\u0CFF]/, "kn-IN"], [/[\u0900-\u097F]/, "hi-IN"]];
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

export default function Genie({ onChange, onView }: { onChange: (changed: boolean) => void; onView: (view: any) => void }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [log, setLog] = useState<{ role: string; content: string; cards?: any[] }[]>([]);
  const [steps, setSteps] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const active = useRef<any>(null);
  const [cart, setCart] = useState<any>({ items: [], subtotal: 0 });
  useEffect(() => {
    if (!open) return;
    const load = () => call("/cart").then(setCart).catch(() => {});
    load();
    const timer = setInterval(load, 2000);
    return () => clearInterval(timer);
  }, [open]);
  const [lang, setLang] = useState("en-IN");
  const state = useRef<{ pending: unknown; memory: string[] }>({ pending: null, memory: [] });

  const seen = useRef<Record<string, string>>({});
  useEffect(() => { // push live order status into the chat
    const timer = setInterval(() => call("/orders").then((orders: any[]) => {
      for (const o of orders.slice(0, 1)) {
        if (seen.current[o.order_id] && seen.current[o.order_id] !== o.status)
          setLog(l => [...l, { role: "assistant", content: `Order update: ${o.restaurant} is now ${label(o.status)}.` }]);
        seen.current[o.order_id] = o.status;
      }
    }).catch(() => {}), 5000);
    return () => clearInterval(timer);
  }, []);

  async function send(message: string, spoken = false) {
    if (!message.trim() || busy) return;
    speechSynthesis.cancel();
    const messages = [...log, { role: "user", content: message }];
    setLog(messages); setText(""); setSteps([]); setBusy(true);
    let changed = false;
    let partial = "";
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${sessionStorage.getItem("token")}` },
        body: JSON.stringify({ messages: messages.slice(-20).map(m => ({ ...m, content: m.content.slice(0, 2000) })), ...state.current, lang, group: new URLSearchParams(location.search).get("group") }),
      });
      if (!res.ok || !res.body) throw new Error();
      const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        const lines = (buffer + value).split("\n");
        buffer = lines.pop()!;
        for (const line of lines.filter(Boolean)) {
          const event = JSON.parse(line);
          if (event.delta) {
            partial += event.delta;
            setLog([...messages, { role: "assistant", content: partial }]);
          }
          else if (event.group) {
            history.replaceState(null, "", `/?group=${event.group}`);
            onView({ group: event.group });
            dispatchEvent(new Event("group"));
          }
          else if (event.view) onView(event.view);
          else if (event.sync) onChange(true);
          else if (event.tool) { partial = ""; setSteps(s => [...s, event.tool]); }
          else {
            changed = !!event.changed;
            state.current = { pending: event.pending, memory: event.memory };
            setLog([...messages, { role: "assistant", content: event.reply, cards: event.cards }]);
            const note = speak(event.reply, spoken);
            if (note) setSteps(s => [...s, note]);
          }
        }
      }
    } catch {
      setLog([...messages, { role: "assistant", content: "I couldn’t reach the kitchen. Try again." }]);
    } finally { setBusy(false); onChange(changed); }
  }

  function listen() {
    speechSynthesis.cancel(); // tapping the mic stops Genie talking
    const Recognition = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition;
    if (!Recognition) return setText("Voice input needs Chrome or Edge");
    if (active.current) return active.current.stop(); // second tap turns the mic off
    const mic = new Recognition();
    active.current = mic;
    mic.lang = lang;
    mic.onstart = () => setText("Listening… speak now");
    mic.onerror = (e: any) => setText(["aborted", "no-speech"].includes(e.error) ? "" : `Mic error: ${e.error}`);
    mic.onend = () => { active.current = null; setText(t => (t.startsWith("Listening") ? "" : t)); };
    mic.onresult = (e: any) => send(e.results[0][0].transcript, true);
    mic.start();
  }

  if (!open) return <button className="fixed bottom-4 right-4 z-20 rounded-full bg-brand px-5 py-3 font-bold text-white shadow-lg" onClick={() => setOpen(true)}>Ask Genie</button>;
  return (
    <section aria-label="Genie chat" className="fixed bottom-4 right-4 z-20 flex h-[32rem] max-h-[85vh] w-[24rem] max-w-[92vw] flex-col rounded-2xl border border-brand/20 bg-white shadow-xl">
      <header className="flex justify-between rounded-t-2xl bg-brand p-3 font-bold text-white">Genie<span className="flex gap-4 text-sm">
        <button onClick={() => { speechSynthesis.cancel(); setOpen(false); }}>Hide</button>
        <button onClick={() => { speechSynthesis.cancel(); setLog([]); setSteps([]); state.current = { pending: null, memory: [] }; setOpen(false); }}>End chat</button>
      </span></header>
      <div className="max-h-24 overflow-y-auto border-b bg-mist px-3 py-2 text-sm" aria-label="Live cart">
        <b>Cart · ₹{cart.subtotal}</b>
        {cart.items.length ? cart.items.map((i: any) => <p key={i.dish_id}>{i.quantity} × {i.name}</p>) : <p className="opacity-60">Empty</p>}
      </div>
      <div className="flex-1 space-y-2 overflow-y-auto p-3" aria-live="polite">
        {!log.length && <p className="opacity-70">Try “veg biryani under ₹300” or “kuch meetha chahiye”.</p>}
        {log.map((m, i) => <p key={i} className={`w-fit max-w-[85%] whitespace-pre-wrap rounded-xl px-3 py-2 ${m.role === "user" ? "ml-auto bg-brand text-white" : "bg-mist"}`}>{m.content}</p>)}
        {!!log.at(-1)?.cards?.length && <div className="grid grid-cols-2 gap-2" aria-label="Suggested dishes">
          {log.at(-1)!.cards!.map((c: any) => (
            <button key={c.id} type="button" className="rounded-xl border border-brand/20 p-1 text-left text-xs" onClick={() => send(`Add ${c.name} from ${c.restaurant} to my cart`)}>
              <Photo name={c.name} size="h-20 w-full" />
              <b className="block">{c.name}</b>₹{c.price} · {c.restaurant}
            </button>
          ))}
        </div>}
        {steps.map((s, i) => <p key={i} className="text-xs text-brand">⚙ {s.replaceAll("_", " ")}</p>)}
        {!busy && state.current.pending != null && log.length > 0 && <button className="rounded-lg bg-brand px-3 py-2 text-white" onClick={() => send("yes")}>Yes, confirm</button>}
        {busy && <p className="animate-pulse opacity-60">Genie is working…</p>}
      </div>
      <form className="flex gap-2 p-3" onSubmit={e => { e.preventDefault(); send(text); }}>
        <select aria-label="Voice language" className="w-14 text-sm" value={lang} onChange={e => setLang(e.target.value)}>
          {[["en-IN", "EN"], ["hi-IN", "हि"], ["te-IN", "తె"], ["ta-IN", "த"], ["kn-IN", "ಕ"]].map(([code, short]) => <option key={code} value={code}>{short}</option>)}
        </select>
        <button type="button" aria-label="Speak your order" onClick={listen}>🎤</button>
        <input className="min-w-0 flex-1 rounded-lg border border-brand/25 px-3 py-2" value={text} onChange={e => setText(e.target.value)} aria-label="Message Genie" placeholder="What would you like?" />
        <button className="rounded-lg bg-brand px-3 text-white disabled:opacity-40" disabled={busy}>Send</button>
      </form>
    </section>
  );
}
