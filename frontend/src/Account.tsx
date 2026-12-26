import { useEffect, useState } from "react";
import { call } from "./services/api";

const card = "rounded-xl bg-white p-4 shadow-sm";

export function AccountMenu({ go }: { go: (tab: string) => void }) {
  const [open, setOpen] = useState(false);
  const item = (label: string, act: () => void) => <button key={label} role="menuitem" className="block w-full px-5 py-2 text-left hover:bg-mist" onClick={() => { setOpen(false); act(); }}>{label}</button>;
  return (
    <div className="relative">
      <button aria-label="Account" aria-expanded={open} className="grid h-10 w-10 place-items-center rounded-full bg-ink text-white" onClick={() => setOpen(!open)}>
        <svg viewBox="0 0 24 24" className="h-6 w-6" fill="currentColor"><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 4-6 8-6s8 2 8 6z" /></svg>
      </button>
      {open && <div role="menu" className="absolute right-0 top-12 z-20 w-52 rounded-xl border bg-white py-2 shadow-xl">
        {item("Profile & settings", () => go("Profile"))}
        {item("Orders", () => go("Orders"))}
        {item("Favourites", () => go("Favourites"))}
        {item("Log out", () => { sessionStorage.clear(); location.reload(); })}
      </div>}
    </div>
  );
}

export function Favourites({ add }: { add: (id: string) => void }) {
  const [dishes, setDishes] = useState<any[] | null>(null);
  const load = () => call("/favourites").then(setDishes).catch(() => setDishes([]));
  useEffect(() => { load(); }, []);
  return (
    <>
      <h1 className="text-3xl font-extrabold">Favourites</h1>
      {dishes && !dishes.length && <p>Nothing here yet. Tap ♡ on a dish to save it.</p>}
      {dishes?.map(d => (
        <article key={d.id} className={`${card} flex items-center gap-3`}>
          <div className="mr-auto"><b>{d.name}</b><p className="text-sm opacity-70">{d.restaurant} · ₹{d.price}</p>
            {!d.available && <p className="text-sm text-red-700">Not available with your location or preferences</p>}</div>
          <button className="underline" onClick={() => call("/favourites", "PUT", { dish_id: d.id, liked: false }).then(load)}>Remove</button>
          <button className="rounded-lg bg-brand px-4 py-2 font-semibold text-white disabled:opacity-40" disabled={!d.available} onClick={() => add(d.id)}>Add to cart</button>
        </article>
      ))}
    </>
  );
}

function Section({ title, summary, children }: any) {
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
