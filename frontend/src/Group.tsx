import { useEffect, useState } from "react";
import { call } from "./services/api";

const card = "rounded-2xl bg-white p-4 shadow-sm";
const btn = "rounded-full bg-brand px-5 py-2.5 font-semibold text-white disabled:opacity-40";
const photo = (name: string) => `/photos/${name.replace(/\s*\(.*?\)/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-")}.jpg`;
const Img = ({ name, size }: { name: string; size: string }) => <span className={`block shrink-0 overflow-hidden rounded-xl bg-gradient-to-br from-brand to-black ${size}`}><img className="h-full w-full object-cover" alt="" loading="lazy" src={photo(name)} onError={e => { e.currentTarget.style.display = "none"; }} /></span>;
const fromUrl = () => new URLSearchParams(location.search).get("group") ?? "";

function Hero({ title, text, children }: any) {
  return (
    <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-green-900 via-green-700 to-black p-8 text-white">
      {["🍕", "🥟", "🍰"].map((f, i) => <span key={f} aria-hidden="true" className="float absolute text-5xl" style={{ right: `${6 + i * 11}%`, top: i % 2 ? "55%" : "12%", animationDelay: `${i * 0.7}s` }}>{f}</span>)}
      <h1 className="relative max-w-lg text-4xl font-extrabold">{title}</h1>
      <p className="relative mt-2 max-w-md opacity-90">{text}</p>
      <div className="relative mt-4 flex flex-wrap gap-3">{children}</div>
    </div>
  );
}

export default function Group({ restaurants, done }: { restaurants: any[]; done: () => void }) {
  const [code, setCode] = useState(fromUrl());
  const [data, setData] = useState<any>(null);
  const [preview, setPreview] = useState<any>(null);
  const [high, setHigh] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");
  const run = (task: () => Promise<unknown>) => { setError(""); task().catch(e => setError(e.message)); };
  const open = (next: string) => { history.replaceState(null, "", next ? `/?group=${next}` : "/"); setCode(next); setData(null); setPreview(null); };
  useEffect(() => {
    const changed = () => setCode(fromUrl());
    addEventListener("group", changed);
    return () => removeEventListener("group", changed);
  }, []);
  useEffect(() => {
    const changed = () => setCode(new URLSearchParams(location.search).get("group") ?? "");
    addEventListener("group", changed);
    return () => removeEventListener("group", changed);
  }, []);
  useEffect(() => {
    if (!code) return;
    const load = () => call(`/groups/${code}`).then(setData).catch(e => setError(e.message));
    load();
    const timer = setInterval(load, 4000);
    return () => clearInterval(timer);
  }, [code]);
  const set = (dish_id: string, quantity: number) => run(async () => { setData(await call(`/groups/${code}/items`, "PUT", { dish_id, quantity })); setPreview(null); });
  const alert = error && <p role="alert" className="rounded-xl bg-red-50 p-3 text-red-700">{error}</p>;

  if (!code) return (
    <>
      <Hero title="Better together: order as a group" text="Pick a restaurant, share the link, and friends add their own dishes." />
      {alert}
      <h2 className="text-xl font-bold">Choose where to eat</h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {restaurants.filter(r => r.is_open).map(r => (
          <button key={r.id} className={`${card} p-2 text-left transition hover:-translate-y-1 hover:shadow-lg`} onClick={() => run(async () => open((await call("/groups", "POST", { restaurant_id: r.id })).code))}>
            <Img name={r.cover ?? r.cuisine} size="h-32 w-full" />
            <b className="mt-2 block">{r.name}</b>
            <span className="text-sm opacity-70">★ {r.rating} · {r.cuisine}</span>
          </button>
        ))}
      </div>
    </>
  );
  if (!data) return <div className={card}>{alert || "Loading the group…"}<button className="ml-3 underline" onClick={() => open("")}>Leave</button></div>;
  const mine = (id: string) => data.items.find((i: any) => i.mine && i.dish_id === id)?.quantity ?? 0;
  return (
    <>
      <Hero title={`Group order at ${data.restaurant.name}`} text={data.host ? "Share the link, then preview when everyone has added." : "Add your dishes. The host places the order."}>
        <button className="rounded-full bg-white px-5 py-2.5 font-semibold text-ink" onClick={() => run(async () => { await navigator.clipboard.writeText(`${location.origin}/?group=${code}`); setCopied(true); })}>{copied ? "Link copied ✓" : "Copy invite link"}</button>
        <button className="rounded-full border border-white/60 px-5 py-2.5" onClick={() => open("")}>Leave group</button>
      </Hero>
      {alert}
      <div className={`${card} grid gap-3`}>
        {!data.items.length && <p className="opacity-70">No dishes yet. Add the first one below.</p>}
        {data.items.map((i: any) => (
          <div key={i.by + i.dish_id} className="flex items-center gap-3 border-b pb-2">
            <span className="grid h-9 w-9 place-items-center rounded-full bg-ink font-bold text-white">{i.by[0].toUpperCase()}</span>
            <span className="mr-auto">{i.quantity} × {i.name}<br /><span className="text-sm opacity-70">{i.by}</span></span>
            <span>₹{i.price * i.quantity}</span>
            {i.mine && <button className="underline" onClick={() => set(i.dish_id, 0)}>Remove</button>}
          </div>
        ))}
        <p className="text-right text-3xl font-extrabold">₹{data.subtotal}</p>
        {data.host && !preview && <button className={btn} disabled={!data.items.length} onClick={() => run(async () => setPreview(await call(`/groups/${code}/preview`, "POST")))}>Preview group order</button>}
        {preview && <>
          <p>Arrives in about {preview.eta_minutes} min.</p>
          {preview.needs_high_value_confirmation && <label><input type="checkbox" checked={high} onChange={e => setHigh(e.target.checked)} /> I confirm an order above ₹2,000</label>}
          <button className={btn} onClick={() => run(async () => { await call("/orders", "POST", { confirmation_id: preview.confirmation_id, confirm_high_value: high }); open(""); done(); })}>Confirm order</button>
        </>}
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        {data.dishes.map((d: any) => (
          <div key={d.id} className={`${card} flex items-center gap-3 p-3`}>
            <Img name={d.name} size="h-20 w-20" />
            <span className="mr-auto"><b>{d.name}</b><br />₹{d.price} <span className="text-sm opacity-70">· spice {d.spice_level}/5</span></span>
            <button className={btn} onClick={() => set(d.id, mine(d.id) + 1)}>{mine(d.id) ? `Add (${mine(d.id)})` : "Add"}</button>
          </div>
        ))}
      </div>
    </>
  );
}
