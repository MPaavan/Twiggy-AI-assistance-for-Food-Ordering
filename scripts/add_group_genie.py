"""Group ordering through Genie, plus a sectioned profile page. Safe to run again."""
import runpy
from pathlib import Path

if not Path("backend/app/groups.py").exists():
    runpy.run_path("scripts/add_group.py")

def edit(path, old, new):
    p = Path(path)
    t = p.read_text(encoding="utf-8-sig")
    if new not in t:
        assert old in t, f"{path} not as expected: {old[:40]}"
        p.write_text(t.replace(old, new, 1), encoding="utf-8")

A = "backend/app/agent.py"
edit(A, "    memory: list[str] = Field(default_factory=list, max_length=30)\n",
     "    memory: list[str] = Field(default_factory=list, max_length=30)\n    group: str | None = Field(None, max_length=40)\n")
edit(A, "LOCAL = [\n", '''LOCAL = [
    local("group_order", "Shared group order. start needs restaurant_id; add needs dish_id and quantity; view; preview (host only).",
          action={"type": "string", "enum": ["start", "add", "view", "preview"]}, restaurant_id="string", dish_id="string", quantity="integer"),
''')
start = '            messages = [{"role": "system", "content": system}]'
edit(A, start, '''            if chat.group:
                system += "\\nA group order is open. Add dishes with group_order, not add_to_cart. Preview it with group_order."
''' + start)
edit(A, '                        if name == "my_orders":\n', '''                        if name == "group_order":
                            action, base = args.get("action"), "http://genie/api/groups"
                            if action == "start":
                                res = await http.post(base, json={"restaurant_id": args.get("restaurant_id", "")})
                                if res.is_success:
                                    chat.group = res.json()["code"]
                                    yield {"group": chat.group}
                            elif not chat.group:
                                res = None
                            elif action == "add":
                                res = await http.put(f"{base}/{chat.group}/items", json={"dish_id": args.get("dish_id", ""), "quantity": args.get("quantity", 1)})
                            elif action == "preview":
                                res = await http.post(f"{base}/{chat.group}/preview")
                                if res.is_success:
                                    data = res.json()
                                    pending = Pending(confirmation_id=data["confirmation_id"], large=data["needs_high_value_confirmation"])
                            else:
                                res = await http.get(f"{base}/{chat.group}")
                            data = res.json() if res else {"detail": "No group order is open. Start one first."}
                            messages.append({"role": "tool", "tool_call_id": call["id"], "content":
                                json.dumps({k: v for k, v in data.items() if k not in ("dishes", "restaurant")}, ensure_ascii=False)})
                            continue
                        if name == "my_orders":
''')

G = "frontend/src/Genie.tsx"
edit(G, "...state.current, lang }),", '...state.current, lang, group: new URLSearchParams(location.search).get("group") }),')
edit(G, "if (event.view) onView(event.view);", '''if (event.group) {
            history.replaceState(null, "", `/?group=${event.group}`);
            onView({ group: event.group });
            dispatchEvent(new Event("group"));
          }
          else if (event.view) onView(event.view);''')
edit("frontend/src/Group.tsx", "  useEffect(() => {\n    if (!code) return;", '''  useEffect(() => {
    const changed = () => setCode(new URLSearchParams(location.search).get("group") ?? "");
    addEventListener("group", changed);
    return () => removeEventListener("group", changed);
  }, []);
  useEffect(() => {
    if (!code) return;''')
edit("frontend/src/App.tsx", 'onView={v => { setTab("Restaurants");', 'onView={v => { if (v.group) return setTab("Group"); setTab("Restaurants");')

acc = Path("frontend/src/Account.tsx")
t = acc.read_text(encoding="utf-8-sig")
if "function Section" not in t:
    t = t[:t.index("export function Profile(")] + '''function Section({ title, summary, children }: any) {
  const [editing, setEditing] = useState(false);
  return (
    <div className={`${card} grid gap-3`}>
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold">{title}</h2>
        <button className="rounded-full border border-brand/30 px-4 py-1" onClick={() => setEditing(!editing)}>{editing ? "Done" : "Edit"}</button>
      </div>
      {editing ? children : <p className="opacity-70">{summary}</p>}
    </div>
  );
}

export function Profile({ profile, cities, save, moveTo }: any) {
  if (!profile) return null;
  const box = "w-full rounded-lg border border-brand/25 p-2";
  return (
    <>
      <h1 className="text-3xl font-extrabold">Your account</h1>
      <Section title="Delivery location" summary={profile.city}>
        <select className={box} aria-label="City" value={profile.city} onChange={e => moveTo(e.target.value)}>{cities.map((c: string) => <option key={c}>{c}</option>)}</select>
      </Section>
      <Section title="Food preferences" summary={`${profile.diet}. Avoids ${profile.allergens.join(", ") || "nothing"}. Budget Rs ${profile.budget}.`}>
        <label>Diet<select className={box} value={profile.diet} onChange={e => save({ diet: e.target.value })}>{["veg", "jain", "eggetarian", "nonveg"].map(d => <option key={d}>{d}</option>)}</select></label>
        <label>Budget<input key={profile.budget} className={box} type="number" min={1} defaultValue={profile.budget} onBlur={e => Number(e.target.value) > 0 && save({ budget: Number(e.target.value) })} /></label>
        <p className="text-sm opacity-70">Allergies are set under Filters.</p>
      </Section>
      <Section title="Address" summary={profile.address || "No saved address yet."}>
        <input key={profile.address} className={box} aria-label="Address" maxLength={200} defaultValue={profile.address ?? ""} onBlur={e => save({ address: e.target.value })} />
      </Section>
      <button className="justify-self-start rounded-full border border-brand/30 bg-white px-5 py-2" onClick={() => { sessionStorage.clear(); location.reload(); }}>Log out</button>
    </>
  );
}
'''
    acc.write_text(t, encoding="utf-8")
print("GENIE GROUP ORDERING ADDED")
