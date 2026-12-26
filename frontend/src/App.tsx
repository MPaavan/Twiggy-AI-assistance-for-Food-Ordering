import { useEffect, useState } from "react";
import { call } from "./services/api";
import Genie from "./Genie";
import Group from "./Group";
import { AccountMenu, Favourites, Profile } from "./Account";
import { NONE, Filters, DishCard, Orders, group } from "./Parts";

const CITIES = ["Hyderabad", "Bengaluru", "Pune", "Chennai", "Mumbai", "Delhi"];
const DIETS = { veg: "Veg: no meat, fish or egg", jain: "Jain: Jain-friendly veg dishes only", eggetarian: "Eggetarian: veg and egg", nonveg: "Non-veg: everything" };
const btn = "rounded-lg bg-brand px-4 py-2 font-semibold text-white disabled:opacity-40";
const field = "rounded-lg border border-brand/25 bg-white px-3 py-2";
const card = "rounded-xl bg-white shadow-sm";
const ALLERGENS = ["dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"];
const EMPTY = { items: [] as any[], subtotal: 0 };

// Photos come from scripts/photos.py; the coloured box shows if one is missing.
const slug = (s: string) => s.replace(/\s*\(.*?\)/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const Photo = ({ name, size = "h-44", first }: { name: string; size?: string; first?: string }) => (
  <span className={`relative block shrink-0 overflow-hidden rounded-xl bg-gradient-to-br from-brand to-black ${size}`}>
    <img key={first ?? name} className="absolute inset-0 h-full w-full object-cover" alt="" loading="lazy"
      src={`/photos/${first ?? slug(name)}.jpg`} onError={e => {
        const img = e.currentTarget;
        if (first && !img.dataset.tried) { img.dataset.tried = "1"; img.src = `/photos/${slug(name)}.jpg`; }
        else img.style.display = "none";
      }} />
  </span>
);

export default function App() {
  const [picks, setPicks] = useState<string[] | null>(null);
  const [tab, setTab] = useState(new URLSearchParams(location.search).has("group") ? "Group" : "Restaurants");
  const [signedIn, setSignedIn] = useState(!!sessionStorage.getItem("token"));
  const [error, setError] = useState("");
  const [city, setCity] = useState("");
  const [profile, setProfile] = useState<any>(null);
  const [search, setSearch] = useState("");
  const [veg, setVeg] = useState(false);
  const [filters, setFilters] = useState(NONE);
  const [showFilters, setShowFilters] = useState(false);
  const [hits, setHits] = useState<any[]>([]);
  const [list, setList] = useState<any[]>([]);
  const [menu, setMenu] = useState<any>(null);
  const [cart, setCart] = useState(EMPTY);
  const [preview, setPreview] = useState<any>(null);

  const run = (task: () => Promise<unknown>) => { setError(""); task().catch(e => setError(e.message)); };

  useEffect(() => {
    if (signedIn) run(async () => { const me = await call("/me"); setProfile(me); setCity(me.city); setCart(await call("/cart")); });
  }, [signedIn]);
  useEffect(() => {
    if (city) run(async () => setList(await call(`/restaurants?veg_only=${veg}`)));
  }, [city, veg, profile]);

  useEffect(() => {
    if (!search.trim() || !city) return setHits([]);
    const timer = setTimeout(() => run(async () => setHits(await call(`/restaurants?dish=${encodeURIComponent(search.trim())}&veg_only=${veg}`))), 300);
    return () => clearTimeout(timer);
  }, [search, city, veg, profile]);

  const changeCity = (next: string) => run(async () => {
    if (cart.items.length && !confirm("Changing city empties your cart. Continue?")) return;
    await call("/me/city", "PUT", { city: next });
    setCity(next); setProfile({ ...profile, city: next }); setCart(EMPTY); setPreview(null); setMenu(null); setFilters(NONE);
  });
  const saveProfile = (patch: object) => run(async () => {
    setProfile(await call("/me", "PUT", { ...profile, city, ...patch }));
    setCart(await call("/cart")); setPreview(null); setFilters(NONE);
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

  const term = search.trim().toLowerCase();
  const order_by: Record<string, (a: any, b: any) => number> = {
    "Rating: high to low": (a, b) => b.rating - a.rating, "Cost: low to high": (a, b) => a.price_band - b.price_band,
    "Cost: high to low": (a, b) => b.price_band - a.price_band, "Delivery time": (a, b) => a.eta_minutes - b.eta_minutes,
  };
  const shown = list
    .map(r => ({ ...r, matches: hits.find(h => h.id === r.id)?.matches ?? [] }))
    .filter(r => (!picks || picks.includes(r.id)) && (!term || r.matches.length || `${r.name} ${r.cuisine}`.toLowerCase().includes(term))
      && (!filters.cuisines.length || filters.cuisines.includes(r.cuisine)) && r.rating >= filters.rating && (!filters.cost || r.price_band <= filters.cost))
    .sort(order_by[filters.sort] ?? (() => 0));
  const chip = (on: boolean) => `rounded-full border px-4 py-1.5 ${on ? "border-brand bg-brand text-white" : "border-brand/25 bg-white"}`;

  return (
    <>
      <header className="sticky top-0 z-10 flex flex-wrap items-center gap-4 border-b border-brand/10 bg-white px-4 py-3">
        <button className="text-2xl font-extrabold text-brand" onClick={() => { setTab("Restaurants"); setMenu(null); }}>Twiggy Genie</button>
        <nav className="mr-auto flex gap-1">{["Restaurants", "Cart", "Group", "Orders"].map(t => (
          <button key={t} className={`rounded-full px-4 py-1.5 font-semibold ${tab === t ? "bg-brand text-white" : ""}`} aria-current={tab === t ? "page" : undefined} onClick={() => setTab(t)}>
            {t === "Restaurants" ? "Home" : t}{t === "Cart" && cart.items.length > 0 && ` (${cart.items.reduce((n, i) => n + i.quantity, 0)})`}
          </button>))}</nav>
        <AccountMenu go={setTab} />
      </header>
      <main className="mx-auto grid max-w-5xl gap-6 p-4">
        {tab === "Favourites" && <section className="grid gap-3">{alert}<Favourites add={id => setQty(id, qty(id) + 1)} /></section>}
        {tab === "Profile" && <section className="grid gap-3">{alert}<Profile profile={profile} cities={CITIES} save={saveProfile} moveTo={changeCity} /></section>}
        {tab === "Group" && <section className="grid gap-3"><Group restaurants={list} done={() => setTab("Orders")} /></section>}
        {tab === "Orders" && <section className="grid gap-4"><Orders /></section>}
        <section className={tab === "Restaurants" ? "grid content-start gap-4" : "hidden"}>
          {alert}
          {menu ? <>
            <button className="justify-self-start text-brand underline" onClick={() => setMenu(null)}>Back to home</button>
            <Photo name={menu.restaurant.cuisine} size="h-64" />
            <h1 className="text-3xl font-extrabold">{menu.restaurant.name}</h1>
            <p>★ {menu.restaurant.rating} · open {menu.restaurant.open_hours}{!menu.restaurant.is_open && " · Closed now"}</p>
            <div className="grid gap-3 md:grid-cols-2">
              {group(menu.dishes.filter((d: any) => !veg || d.veg_type === "veg")).map(([name, items]) => (
                <DishCard key={name} name={name} items={items} closed={!menu.restaurant.is_open} photo={<Photo name={name} size="h-24 w-24" />}
                  add={(id: string) => setQty(id, qty(id) + 1)}
                  liked={profile?.favourites ?? []} like={(id: string, on: boolean) => run(async () => setProfile({ ...profile, favourites: await call("/favourites", "PUT", { dish_id: id, liked: on }) }))} />
              ))}
            </div>
          </> : <>
            <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-green-900 via-green-700 to-black px-4 py-16 text-center text-white">
              {["🍛", "🥘", "🍜", "🥗", "🍰", "🫓"].map((food, i) => <span key={food} aria-hidden="true" className="float absolute text-4xl" style={{ left: `${[4, 16, 28, 68, 80, 90][i]}%`, top: i % 2 ? "68%" : "8%", animationDelay: `${i * 0.6}s` }}>{food}</span>)}
              <h1 className="relative text-4xl font-extrabold">Hungry in {city}? Dig in!</h1>
              <input className="relative mt-5 w-full max-w-xl rounded-full bg-white px-5 py-3 text-ink" type="search" placeholder="Search for a dish, restaurant or cuisine" aria-label="Search" value={search} onChange={e => setSearch(e.target.value)} />
              <div className="banner-controls relative mt-3 flex flex-wrap items-center justify-center gap-3 text-ink">
  <label className="flex items-center gap-1 rounded-full border border-brand/25 bg-mist px-3 py-1">📍<select className="bg-transparent font-semibold outline-none" aria-label="Delivery location" value={city} onChange={e => changeCity(e.target.value)}>{CITIES.map(c => <option key={c}>{c}</option>)}</select></label>
  <button className={`${chip(false)}`} onClick={() => setShowFilters(true)}>⚙ Filters</button>
              </div>
            </div>
            <h2 className="text-xl font-bold">Pick your craving</h2>
            <div className="flex gap-5 overflow-x-auto p-1">
              {[...new Set<string>(list.map(r => r.cuisine))].map(c => { const on = filters.cuisines.includes(c); return (
                <button key={c} className="grid shrink-0 justify-items-center gap-2" aria-pressed={on} onClick={() => setFilters({ ...filters, cuisines: on ? [] : [c] })}>
                  <span className={`overflow-hidden rounded-full border-4 transition hover:scale-105 ${on ? "border-brand" : "border-white"}`}><Photo name={c} size="h-20 w-20" /></span>
                  <span className={`text-sm ${on ? "font-bold text-brand" : "font-semibold"}`}>{c}</span>
                </button>); })}
            </div>
            {showFilters && <Filters filters={filters} apply={setFilters} close={() => setShowFilters(false)} cuisines={[...new Set<string>(list.map(r => r.cuisine))]}
              eat={<><label className="mb-3 flex gap-2"><input type="checkbox" checked={veg} onChange={e => setVeg(e.target.checked)} /> Show veg only</label>profile && <fieldset className={`flex flex-wrap items-center gap-3 p-3`}>
              <legend className="sr-only">How you eat</legend>
              <b className="w-full">How you eat <span className="font-normal opacity-70">(set this before ordering)</span></b>
              <select className={field} aria-label="Diet" value={profile.diet} onChange={e => saveProfile({ diet: e.target.value })}>
                {Object.entries(DIETS).map(([v, label]) => <option key={v} value={v}>{label}</option>)}
              </select>
              <label>Budget ₹ <input key={profile.budget} className={`${field} w-28`} type="number" min={1} defaultValue={profile.budget}
                onBlur={e => { const budget = Number(e.target.value); if (budget > 0 && budget !== profile.budget) saveProfile({ budget }); }} /></label>
              <input key={profile.address} className={`${field} w-full`} placeholder="Delivery address" aria-label="Delivery address" maxLength={200} defaultValue={profile.address ?? ""}
                onBlur={e => { if (e.target.value !== (profile.address ?? "")) saveProfile({ address: e.target.value }); }} />
              <div className="flex w-full flex-wrap items-center gap-2">
                <span>Allergic to:</span>
                {ALLERGENS.map(a => { const on = profile.allergens.includes(a); return (
                  <button key={a} className={chip(on)} aria-pressed={on}
                    onClick={() => saveProfile({ allergens: on ? profile.allergens.filter((x: string) => x !== a) : [...profile.allergens, a] })}>{a.replace("_", " ")}</button>
                ); })}
              </div>
            </fieldset></>} />}
            {picks && <p className="rounded-lg bg-white p-3">Showing Genie’s picks. <button className="text-brand underline" onClick={() => setPicks(null)}>Show all restaurants</button></p>}
            {!shown.length && <p>Nothing matches. Try another cuisine or turn off a filter.</p>}
            <div className="grid items-start gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {shown.map((r, i) => (
                <button key={r.id} className={`${card} ${i === 0 ? "sm:col-span-2" : ""} flex flex-col p-2 text-left transition hover:-translate-y-1 hover:shadow-lg motion-reduce:transform-none`}
                  onClick={() => run(async () => { setMenu(await call(`/restaurants/${r.id}/menu`)); scrollTo(0, 0); })}>
                  <Photo name={r.cover ?? r.cuisine} size={i === 0 ? "h-64" : "h-44"}
                    first={`place-${([...list].sort((a, b) => a.id.localeCompare(b.id)).findIndex(x => x.id === r.id) % 30) + 1}`} />
                  <span className="mt-2 flex justify-between gap-2 font-bold">{r.name}<span className="h-fit rounded-md bg-amber-300 px-2 text-sm">★ {r.rating}</span></span>
                  {r.matches.length > 0 && <span className="block text-sm text-brand">{r.matches[0].name} · ₹{r.matches[0].price}</span>}
                  <span className="text-sm opacity-70">{r.eta_minutes} min · {r.cuisine} · {"₹".repeat(r.price_band)}{!r.is_open && " · Closed now"}</span>
                </button>
              ))}
            </div>
          </>}
          <a className="text-sm underline opacity-70" href="/photos/credits.html" target="_blank">Photos are illustrations. Credits</a>
        </section>
        <aside className={tab === "Cart" ? `${card} grid gap-3 p-4` : "hidden"}>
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
              await (call("/orders", "POST", { confirmation_id: preview.confirmation_id, confirm_high_value }));
              setPreview(null); setCart(EMPTY); setTab("Orders");
            })}>Confirm order</button>
          </>}
        </aside>
      </main>
      <Genie
        onChange={changed => run(async () => {
          if (changed) { const me = await call("/me"); setProfile(me); setCity(me.city); setMenu(null); }
          setCart(await call("/cart")); setPreview(null);
        })}
        onView={v => { if (v.group) return setTab("Group"); setTab("Restaurants"); setMenu(null); setPicks(v.ids ?? null); setSearch(v.search ?? ""); setVeg(!!v.veg_only); setFilters({ ...NONE, cuisines: v.cuisine ? [v.cuisine] : [], rating: v.top_rated ? 4 : 0 }); }} />
    </>
  );
}




