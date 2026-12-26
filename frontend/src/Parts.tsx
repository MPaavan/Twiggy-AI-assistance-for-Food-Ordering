import { useEffect, useState } from "react";
import { call } from "./services/api";

export const NONE = { sort: "Recommended", cuisines: [] as string[], rating: 0, cost: 0 };
const btn = "rounded-lg bg-brand px-4 py-2 font-semibold text-white disabled:opacity-40";
const TABS = ["Sort by", "Cuisines", "Rating", "Cost", "How you eat"];

export function Filters({ filters, apply, close, cuisines, eat }: any) {
  const [tab, setTab] = useState(TABS[0]);
  const [f, setF] = useState(filters);
  const option = (label: string, on: boolean, pick: () => void, type = "radio") => (
    <label key={label} className="flex items-center gap-3 py-2"><input type={type} className="h-5 w-5 accent-brand" checked={on} onChange={pick} />{label}</label>
  );
  return (
    <div className="fixed inset-0 z-30 grid place-items-center bg-ink/60 p-3" onClick={close}>
      <div role="dialog" aria-modal="true" aria-label="Filters" className="flex h-[32rem] max-h-[90vh] w-full max-w-2xl flex-col rounded-xl bg-white" onClick={e => e.stopPropagation()}>
        <header className="flex justify-between border-b p-4 text-2xl font-bold">Filters<button aria-label="Close" onClick={close}>✕</button></header>
        <div className="flex min-h-0 flex-1">
          <nav className="w-36 shrink-0 bg-mist">{TABS.map(t => <button key={t} className={`block w-full border-l-4 p-3 text-left ${t === tab ? "border-brand bg-white font-bold" : "border-transparent"}`} onClick={() => setTab(t)}>{t}</button>)}</nav>
          <div className="flex-1 overflow-y-auto p-4">
            {tab === "Sort by" && ["Recommended", "Rating: high to low", "Cost: low to high", "Cost: high to low", "Delivery time"].map(s => option(s, f.sort === s, () => setF({ ...f, sort: s })))}
            {tab === "Cuisines" && cuisines.map((c: string) => option(c, f.cuisines.includes(c), () => setF({ ...f, cuisines: f.cuisines.includes(c) ? f.cuisines.filter((x: string) => x !== c) : [...f.cuisines, c] }), "checkbox"))}
            {tab === "Rating" && [0, 3.5, 4, 4.5].map(r => option(r ? `${r} and up` : "Any rating", f.rating === r, () => setF({ ...f, rating: r })))}
            {tab === "Cost" && ["Any price", "₹", "Up to ₹₹", "Up to ₹₹₹"].map((l, i) => option(l, f.cost === i, () => setF({ ...f, cost: i })))}
            {tab === "How you eat" && eat}
          </div>
        </div>
        <footer className="flex justify-end gap-3 border-t p-3">
          <button className="px-4" onClick={() => { apply(NONE); close(); }}>Clear all</button>
          <button className={btn} onClick={() => { apply(f); close(); }}>Apply</button>
        </footer>
      </div>
    </div>
  );
}

const base = (name: string) => name.replace(/\s*\((Regular|Large|Special|Combo)\)$/, "");
export const group = (dishes: any[]) => Object.entries(dishes.reduce((all: any, d) => ({ ...all, [base(d.name)]: [...(all[base(d.name)] ?? []), d] }), {})) as [string, any[]][];

export function DishCard({ name, items, photo, closed, add, liked, like }: any) {
  const [id, setId] = useState(items[0].id);
  const d = items.find((x: any) => x.id === id) ?? items[0];
  return (
    <article className="flex items-center gap-3 rounded-xl bg-white p-3 shadow-sm">
      {photo}
      <div className="min-w-0 flex-1">
        <p className={`text-sm ${d.veg_type === "veg" ? "text-green-700" : "text-red-700"}`}>● {d.veg_type === "veg" ? "Veg" : d.veg_type === "egg" ? "Contains egg" : "Non-veg"}</p>
        <h3 className="font-bold">{name}</h3>
        <select className="my-1 w-full rounded border border-brand/25 p-1 text-sm" aria-label={`${name} option`} value={d.id} onChange={e => setId(e.target.value)}>
          {items.map((x: any) => <option key={x.id} value={x.id}>{x.name.match(/\((\w+)\)$/)?.[1] ?? "Classic"} · ₹{x.price} · spice {x.spice_level}</option>)}
        </select>
        {d.allergens.length > 0 && <p className="text-xs opacity-70">Contains {d.allergens.join(", ")}</p>}
      </div>
      <button className="text-2xl text-brand" aria-label={`Favourite ${name}`} aria-pressed={liked.includes(d.id)} onClick={() => like(d.id, !liked.includes(d.id))}>{liked.includes(d.id) ? "♥" : "♡"}</button>
      <button className={btn} disabled={closed} onClick={() => add(d.id)}>Add</button>
    </article>
  );
}

const STEPS = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];
export const label = (s: string) => s.replaceAll("_", " ").toLowerCase();

const REASONS = ["Ordered by mistake", "Delivery is taking too long", "Want to change items", "Other"];

export function Orders() {
  const [orders, setOrders] = useState<any[] | null>(null);
  const [asking, setAsking] = useState("");
  const [reason, setReason] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const load = () => call("/orders").then(setOrders).catch(e => setError(e.message));
  useEffect(() => { load(); const timer = setInterval(load, 4000); return () => clearInterval(timer); }, []);
  const cancel = (id: string) => {
    setError("");
    call(`/orders/${id}/cancel`, "POST", { reason: note.trim() || reason }).then(() => { setAsking(""); load(); }, e => setError(e.message));
  };
  if (!orders) return <p>{error || "Loading your orders…"}</p>;
  return (
    <>
      <h1 className="text-3xl font-extrabold">Your orders</h1>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {!orders.length && <p>No orders yet.</p>}
      {orders.map(o => (
        <article key={o.order_id} className="rounded-xl bg-white p-4 shadow-sm">
          <p className="font-bold">{o.restaurant} · ₹{o.total}</p>
          <p className="text-sm opacity-70">{o.items.map((i: any) => `${i.quantity} × ${i.name}`).join(", ")}</p>
          {o.status === "CANCELLED"
            ? <p className="mt-2 font-semibold text-red-700">Cancelled{o.cancel_reason && `: ${o.cancel_reason}`}</p>
            : <ol className="mt-2 flex flex-wrap gap-3 text-sm">{STEPS.map((s, i) => <li key={s} className={i <= STEPS.indexOf(o.status) ? "font-semibold text-brand" : "opacity-40"}>{i <= STEPS.indexOf(o.status) ? "●" : "○"} {label(s)}</li>)}</ol>}
          {["PLACED", "ACCEPTED"].includes(o.status) && (asking !== o.order_id
            ? <button className="mt-2 underline" onClick={() => { setAsking(o.order_id); setReason(""); setNote(""); }}>Cancel order</button>
            : <fieldset className="mt-3 grid gap-2">
                <legend className="font-semibold">Why are you cancelling?</legend>
                {REASONS.map(r => <label key={r} className="flex gap-2"><input type="radio" name="why" checked={reason === r} onChange={() => setReason(r)} />{r}</label>)}
                {reason === "Other" && <input className="rounded border border-brand/25 p-2" aria-label="Your reason" placeholder="Tell us why" maxLength={200} value={note} onChange={e => setNote(e.target.value)} />}
                <div className="flex gap-3">
                  <button className={btn} disabled={!reason} onClick={() => cancel(o.order_id)}>Confirm cancellation</button>
                  <button className="underline" onClick={() => setAsking("")}>Keep order</button>
                </div>
              </fieldset>)}
        </article>
      ))}
    </>
  );
}
