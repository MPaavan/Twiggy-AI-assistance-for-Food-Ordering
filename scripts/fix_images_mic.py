"""Uses the downloader's image folders, adds pictures in chat and fixes the mic. Safe to run again."""
import re
from pathlib import Path

def read(p): return Path(p).read_text(encoding="utf-8-sig")
def write(p, t): Path(p).write_text(t, encoding="utf-8")
def edit(p, old, new):
    t = read(p)
    if new not in t:
        assert old in t, f"{p} not as expected: {old[:40]}"
        write(p, t.replace(old, new, 1))

write("frontend/src/Photo.tsx", r'''const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const base = (s: string) => s.replace(/\s*\((combo|large|regular|special)\)\s*$/i, "");

// Tries each folder in turn; the coloured box remains if none has the picture.
export default function Photo({ name, size = "h-44", first, rid }: { name: string; size?: string; first?: string; rid?: string }) {
  const sources = [rid && `/restaurants/${slug(rid)}.jpg`, first && `/photos/${first}.jpg`, `/dishes/${slug(base(name))}.jpg`,
    `/cuisines/${slug(name)}.jpg`, `/photos/${slug(name.replace(/\s*\(.*?\)/g, ""))}.jpg`].filter(Boolean) as string[];
  return (
    <span className={`relative block shrink-0 overflow-hidden rounded-xl bg-gradient-to-br from-brand to-black ${size}`}>
      <img key={sources.join()} className="absolute inset-0 h-full w-full object-cover" alt="" loading="lazy" src={sources[0]}
        onError={e => {
          const img = e.currentTarget;
          const next = Number(img.dataset.next ?? 1);
          if (next < sources.length) { img.dataset.next = String(next + 1); img.src = sources[next]; }
          else img.style.display = "none";
        }} />
    </span>
  );
}
''')

A = "frontend/src/App.tsx"
t = read(A)
if 'from "./Photo"' not in t:
    t, n = re.subn(r"(// [^\n]*\n)?const slug = .*?(?=export default function App)", "", t, flags=re.S)
    assert n == 1, "App.tsx photo code not found"
    t = t.replace('import Genie from "./Genie";\n', 'import Genie from "./Genie";\nimport Photo from "./Photo";\n', 1)
    t = t.replace("<Photo name={r.cover ?? r.cuisine}", "<Photo rid={r.id} name={r.cover ?? r.cuisine}")
    t = t.replace("<Photo name={menu.restaurant.cuisine}", "<Photo rid={menu.restaurant.id} name={menu.restaurant.cuisine}")
    t = t.replace('href="/photos/credits.html" target="_blank">Photos are illustrations. Credits</a>',
                  'href="/photos/credits.html" target="_blank">Photos are illustrations. Credits</a>\n          <a className="text-sm underline opacity-70" href="/image_credits.json" target="_blank">More photo credits</a>')
    write(A, t)

g = Path("frontend/src/Group.tsx")
if g.exists() and 'from "./Photo"' not in read(g):
    t = read(g)
    t = re.sub(r"const photo = \(name: string\) =>[^\n]*\n", "", t)
    t = re.sub(r"const Img = [^\n]*\n", "", t)
    if "<Img " in t:
        t = t.replace("<Img name={r.cover ?? r.cuisine}", "<Photo rid={r.id} name={r.cover ?? r.cuisine}").replace("<Img ", "<Photo ")
        t = t.replace('import { call } from "./services/api";\n', 'import { call } from "./services/api";\nimport Photo from "./Photo";\n', 1)
        write(g, t)

G = "frontend/src/Genie.tsx"
edit(G, 'import { call } from "./services/api";\n', 'import { call } from "./services/api";\nimport Photo from "./Photo";\n')
edit(G, "useState<{ role: string; content: string }[]>", "useState<{ role: string; content: string; cards?: any[] }[]>")
edit(G, "content: event.reply }]);", "content: event.reply, cards: event.cards }]);")
t = read(G)
if "Suggested dishes" not in t:
    block = '''        {!!log.at(-1)?.cards?.length && <div className="grid grid-cols-2 gap-2" aria-label="Suggested dishes">
          {log.at(-1)!.cards!.map((c: any) => (
            <button key={c.id} type="button" className="rounded-xl border border-brand/20 p-1 text-left text-xs" onClick={() => send(`Add ${c.name} from ${c.restaurant} to my cart`)}>
              <Photo name={c.name} size="h-20 w-full" />
              <b className="block">{c.name}</b>₹{c.price} · {c.restaurant}
            </button>
          ))}
        </div>}
'''
    t, n = re.subn(r"([ \t]*\{log\.map\(\(m, i\) => <p key=\{i\}[^\n]*\n)", lambda m: m[1] + block, t, count=1)
    assert n == 1, "Genie.tsx message list not found"
    write(G, t)
edit(G, "const [busy, setBusy] = useState(false);", "const [busy, setBusy] = useState(false);\n  const active = useRef<any>(null);")
edit(G, "const mic = new Recognition();", '''if (active.current) return active.current.stop(); // second tap turns the mic off
    const mic = new Recognition();
    active.current = mic;''')
t = read(G)
t = re.sub(r"mic\.onerror = [^\n]*\n", 'mic.onerror = (e: any) => setText(["aborted", "no-speech"].includes(e.error) ? "" : `Mic error: ${e.error}`);\n', t)
t = re.sub(r"mic\.onend = [^\n]*\n", 'mic.onend = () => { active.current = null; setText(t => (t.startsWith("Listening") ? "" : t)); };\n', t)
write(G, t)

P = "backend/app/agent.py"
edit(P, "found, changed, corrected = [], False, False\n", "found, changed, corrected = [], False, False\n            cards = []\n")
edit(P, '''                        if name == "search_restaurants" and not result.is_error:
''', '''                        if name == "search_restaurants" and not result.is_error:
                            cards = [d | {"restaurant": r["name"]} for r in data["result"] if r["is_open"] for d in r["matches"][:1]][:4]
''')
edit(P, '"usage": used, "changed": changed}', '"usage": used, "changed": changed, "cards": cards}')
print("IMAGES AND MIC FIXED")
