import { useEffect, useState } from "react";
import { call } from "./services/api";

const CITIES = ["Hyderabad", "Bengaluru", "Pune", "Chennai", "Mumbai", "Delhi"];
const DIETS = { veg: "Veg: no meat, fish or egg", jain: "Jain: Jain-friendly veg dishes only", eggetarian: "Eggetarian: veg and egg", nonveg: "Non-veg: everything" };
const btn = "rounded-lg bg-brand px-4 py-2 font-semibold text-white disabled:opacity-40";
const field = "rounded-lg border border-brand/25 bg-white px-3 py-2";
const card = "rounded-xl bg-white shadow-sm";
const ALLERGENS = ["dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"];
const EMPTY = { items: [] as any[], subtotal: 0 };

// Photos come from scripts/photos.py; the coloured box shows if one is missing.
const slug = (s: string) => s.replace(/\s*\(.*?\)/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const Photo = ({ name, size = "h-44" }: { name: string; size?: string }) => (
  <span className={`relative block shrink-0 overflow-hidden rounded-xl bg-gradient-to-br from-brand to-sky-400 ${size}`}>
    <img key={name} className="absolute inset-0 h-full w-full object-cover" alt="" loading="lazy"
      src={`/photos/${slug(name)}.jpg`} onError={e => { e.currentTarget.style.display = "none"; }} />
  </span>
);

export default function App() {
  const [signedIn, setSignedIn] = useState(!!sessionStorage.getItem("token"));
  const [error, setError] = useState("");
  const [city, setCity] = useState("");
  const [profile, setProfile] = useState<any>(null);
  const [search, setSearch] = useState("");
  const [veg, setVeg] = useState(false);
  const [cuisine, setCuisine] = useState("All");
  const [top, setTop] = useState(false);
  const [list, setList] = useState<any[]>([]);
  const [menu, setMenu] = useState<any>(null);
  const [cart, setCart] = useState(EMPTY);
  const [preview, setPreview] = useState<any>(null);
  const [order, setOrder] = useState<any>(null);

  const run = (task: () => Promise<unknown>) => { setError(""); task().catch(e => setError(e.message)); };

  useEffect(() => {
    if (signedIn) run(async () => { const me = await call("/me"); setProfile(me); setCity(me.city); setCart(await call("/cart")); });
  }, [signedIn]);
  useEffect(() => {
    if (city) run(async () => setList(await call(`/restaurants?veg_only=${veg}`)));
  }, [city, veg, profile]);

  const changeCity = (next: string) => run(async () => {
    if (cart.items.length && !confirm("Changing city empties your cart. Continue?")) return;
    await call("/me/city", "PUT", { city: next });
    setCity(next); setProfile({ ...profile, city: next }); setCart(EMPTY); setPreview(null); setMenu(null); setCuisine("All");
  });
  const saveProfile = (patch: object) => run(async () => {
    setProfile(await call("/me", "PUT", { ...profile, city, ...patch }));
    setCart(await call("/cart")); setPreview(null); setCuisine("All");
  });
  const setQty = (dish_id: string, quantity: number) =>
    run(async () => { setCart(await call("/cart", "PUT", { dish_id, quantity })); setPreview(null); });
  const qty = (id: string) => cart.items.find(i => i.dish_id === id)?.quantity ?? 0;

  function auth(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const signup = (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "signup";
    // New accounts start open; diet, allergies, city and budget are set after login.
    const profile = { diet: "nonveg", city: "Hyderabad", budget: 500, allergens: [] };
    run(async () => {
      const body = { email: f.get("email"), password: f.get("password"), ...(signup && { profile }) };
      sessionStorage.setItem("token", (await call(`/auth/${signup ? "signup" : "login"}`, "POST", body)).token);
      setSignedIn(true);
    });
  }

  const alert = error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-red-700">{error}</p>;

  if (!signedIn) return (
    <form onSubmit={auth} className={`${card} mx-auto my-8 grid max-w-md gap-3 p-6`}>
      <h1 className="text-4xl font-extrabold text-brand">Twiggy Genie</h1>
      <input className={field} name="email" type="email" placeholder="Email" aria-label="Email" required />
      <input className={field} name="password" type="password" placeholder="Password (8+ characters)" aria-label="Password" minLength={8} required />
      <button className={btn} value="login">Log in</button>
      <button className={btn} value="signup">Sign up</button>
      {alert}
    </form>
  );

  const shown = list.filter(r => r.name.toLowerCase().includes(search.toLowerCase()) && (cuisine === "All" || r.cuisine === cuisine) && (!top || r.rating >= 4));
  const chip = (on: boolean) => `rounded-full border px-4 py-1.5 ${on ? "border-brand bg-brand text-white" : "border-brand/25 bg-white"}`;

  return (
    <>
      <header className="sticky top-0 z-10 flex flex-wrap items-center gap-4 border-b border-brand/10 bg-white px-4 py-3">
        <button className="mr-auto text-2xl font-extrabold text-brand" onClick={() => setMenu(null)}>Twiggy Genie</button>
        <label>Deliver in <select className={field} value={city} onChange={e => changeCity(e.target.value)}>{CITIES.map(c => <option key={c}>{c}</option>)}</select></label>
        <label className="flex items-center gap-2"><input type="checkbox" className="h-5 w-5 accent-brand" checked={veg} onChange={e => setVeg(e.target.checked)} /> Veg only</label>
        <a href="#cart" className="lg:hidden">Cart ({cart.items.length})</a>
        <button className="underline" onClick={() => { sessionStorage.clear(); location.reload(); }}>Log out</button>
      </header>
      <main className="mx-auto grid max-w-6xl gap-6 p-4 lg:grid-cols-[1fr_20rem]">
        <section className="grid content-start gap-4">
          {alert}
          {menu ? <>
            <button className="justify-self-start text-brand underline" onClick={() => setMenu(null)}>Back to restaurants</button>
            <Photo name={menu.restaurant.cuisine} size="h-64" />
            <h1 className="text-3xl font-extrabold">{menu.restaurant.name}</h1>
            <p>★ {menu.restaurant.rating} · open {menu.restaurant.open_hours}{!menu.restaurant.is_open && " · Closed now"}</p>
            <div className="grid gap-3 md:grid-cols-2">
              {menu.dishes.filter((d: any) => !veg || d.veg_type === "veg").map((d: any) => (
                <article key={d.id} className={`${card} flex items-center gap-3 p-3`}>
                  <Photo name={d.name} size="h-24 w-24" />
                  <div className="mr-auto">
                    <p className={`text-sm ${d.veg_type === "veg" ? "text-green-700" : "text-red-700"}`}>{d.veg_type === "veg" ? "● Veg" : d.veg_type === "egg" ? "● Contains egg" : "● Non-veg"}</p>
                    <h3 className="font-bold">{d.name}</h3>
                    <p>₹{d.price}</p>
                    <p className="text-sm opacity-70">Spice {d.spice_level}/5{d.allergens.length > 0 && ` · ${d.allergens.join(", ")}`}</p>
                  </div>
                  <button className={btn} disabled={!menu.restaurant.is_open} onClick={() => setQty(d.id, qty(d.id) + 1)}>{qty(d.id) ? `Add (${qty(d.id)})` : "Add"}</button>
                </article>
              ))}
            </div>
          </> : <>
            <h1 className="text-4xl font-extrabold">What sounds good in {city}?</h1>
            <input className={field} type="search" placeholder="Search restaurants" aria-label="Search restaurants" value={search} onChange={e => setSearch(e.target.value)} />
            {profile && <fieldset className={`${card} flex flex-wrap items-center gap-3 p-3`}>
              <legend className="sr-only">How you eat</legend>
              <b className="w-full">How you eat <span className="font-normal opacity-70">(set this before ordering)</span></b>
              <select className={field} aria-label="Diet" value={profile.diet} onChange={e => saveProfile({ diet: e.target.value })}>
                {Object.entries(DIETS).map(([v, label]) => <option key={v} value={v}>{label}</option>)}
              </select>
              <label>Budget ₹ <input key={profile.budget} className={`${field} w-28`} type="number" min={1} defaultValue={profile.budget}
                onBlur={e => { const budget = Number(e.target.value); if (budget > 0 && budget !== profile.budget) saveProfile({ budget }); }} /></label>
              <div className="flex w-full flex-wrap items-center gap-2">
                <span>Allergic to:</span>
                {ALLERGENS.map(a => { const on = profile.allergens.includes(a); return (
                  <button key={a} className={chip(on)} aria-pressed={on}
                    onClick={() => saveProfile({ allergens: on ? profile.allergens.filter((x: string) => x !== a) : [...profile.allergens, a] })}>{a.replace("_", " ")}</button>
                ); })}
              </div>
            </fieldset>}
            <div className="flex flex-wrap gap-2">
              {["All", ...new Set<string>(list.map(r => r.cuisine))].map(c => <button key={c} className={chip(cuisine === c)} aria-pressed={cuisine === c} onClick={() => setCuisine(c)}>{c}</button>)}
              <button className={chip(top)} aria-pressed={top} onClick={() => setTop(!top)}>Rated 4 and up</button>
            </div>
            {!shown.length && <p>Nothing matches. Try another cuisine or turn off a filter.</p>}
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {shown.map((r, i) => (
                <button key={r.id} className={`${card} ${i === 0 ? "sm:col-span-2" : ""} p-2 text-left transition hover:-translate-y-1 hover:shadow-lg motion-reduce:transform-none`}
                  onClick={() => run(async () => { setMenu(await call(`/restaurants/${r.id}/menu`)); scrollTo(0, 0); })}>
                  <Photo name={r.cover ?? r.cuisine} size={i === 0 ? "h-64" : "h-44"} />
                  <span className="mt-2 flex justify-between gap-2 font-bold">{r.name}<span className="h-fit rounded-md bg-amber-300 px-2 text-sm">★ {r.rating}</span></span>
                  <span className="text-sm opacity-70">{r.cuisine} · {"₹".repeat(r.price_band)}{!r.is_open && " · Closed now"}</span>
                </button>
              ))}
            </div>
          </>}
          <a className="text-sm underline opacity-70" href="/photos/credits.html" target="_blank">Photos are illustrations. Credits</a>
        </section>
        <aside id="cart" className={`${card} grid gap-3 self-start p-4 lg:sticky lg:top-20`}>
          <h2 className="text-2xl font-bold">Your cart</h2>
          {!cart.items.length && <p className="opacity-70">Your cart is empty.</p>}
          {cart.items.map(i => (
            <div key={i.dish_id} className="flex justify-between gap-2 border-b pb-2">
              <span>{i.name}<br />₹{i.price * i.quantity}</span>
              <span className="whitespace-nowrap">
                <button className="px-2 text-xl" aria-label={`Remove one ${i.name}`} onClick={() => setQty(i.dish_id, i.quantity - 1)}>−</button>
                {i.quantity}
                <button className="px-2 text-xl" aria-label={`Add one ${i.name}`} onClick={() => setQty(i.dish_id, i.quantity + 1)}>+</button>
              </span>
            </div>
          ))}
          <p className="font-bold">Total ₹{cart.subtotal}</p>
          {cart.items.length > 0 && !preview && <button className={btn} onClick={() => run(async () => setPreview(await call("/orders/preview", "POST")))}>Preview order</button>}
          {preview && <>
            <p>{preview.restaurant}: ₹{preview.total}, about {preview.eta_minutes} min</p>
            {preview.over_budget && <p className="text-red-700">This is over your budget.</p>}
            {preview.needs_high_value_confirmation && <label><input type="checkbox" id="high" /> I confirm an order above ₹2,000</label>}
            <button className={btn} onClick={() => run(async () => {
              const confirm_high_value = (document.getElementById("high") as HTMLInputElement | null)?.checked ?? false;
              setOrder(await call("/orders", "POST", { confirmation_id: preview.confirmation_id, confirm_high_value }));
              setPreview(null); setCart(EMPTY);
            })}>Confirm order</button>
          </>}
          {order && <div className="grid gap-2 rounded-lg bg-mist p-3" role="status">
            <b>Order {order.status.replaceAll("_", " ").toLowerCase()}</b>
            <button className="underline" onClick={() => run(async () => setOrder(await call(`/orders/${order.order_id}`)))}>Refresh status</button>
            <button className="underline" onClick={() => run(async () => setOrder(await call(`/orders/${order.order_id}/cancel`, "POST")))}>Cancel order</button>
          </div>}
        </aside>
      </main>
    </>
  );
}
