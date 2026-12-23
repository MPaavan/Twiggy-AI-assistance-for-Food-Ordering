import { useEffect, useState } from "react";
import { call } from "./services/api";

const btn = "rounded-md bg-marigold px-4 py-2 font-semibold";
const box = "rounded-md border border-jamun/20 bg-white p-3";

export default function App() {
  const [signedIn, setSignedIn] = useState(!!sessionStorage.getItem("token"));
  const [error, setError] = useState("");
  const [list, setList] = useState<any[]>([]);
  const [menu, setMenu] = useState<any>(null);
  const [cart, setCart] = useState<any>({ items: [], subtotal: 0 });
  const [preview, setPreview] = useState<any>(null);
  const [order, setOrder] = useState<any>(null);

  const run = (task: () => Promise<unknown>) => { setError(""); task().catch(e => setError(e.message)); };

  useEffect(() => {
    if (signedIn) run(async () => { setList(await call("/restaurants")); setCart(await call("/cart")); });
  }, [signedIn]);

  const setQty = (dish_id: string, quantity: number) =>
    run(async () => { setCart(await call("/cart", "PUT", { dish_id, quantity })); setPreview(null); });

  function auth(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const signup = (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "signup";
    const profile = {
      diet: f.get("diet"), city: f.get("city"), budget: Number(f.get("budget")),
      allergens: String(f.get("allergens")).split(",").map(a => a.trim()).filter(Boolean),
    };
    run(async () => {
      const body = { email: f.get("email"), password: f.get("password"), ...(signup && { profile }) };
      sessionStorage.setItem("token", (await call(`/auth/${signup ? "signup" : "login"}`, "POST", body)).token);
      setSignedIn(true);
    });
  }

  const alert = error && <p role="alert" className="my-3 text-chilli">{error}</p>;

  if (!signedIn) return (
    <form onSubmit={auth} className="mx-auto grid max-w-sm gap-3 p-6">
      <h1 className="font-display text-4xl font-extrabold">Twiggy Genie</h1>
      <input className={box} name="email" type="email" placeholder="Email" aria-label="Email" required />
      <input className={box} name="password" type="password" placeholder="Password (8+ characters)" aria-label="Password" minLength={8} required />
      <p>For new accounts:</p>
      <select className={box} name="diet" aria-label="Diet">{["veg", "jain", "eggetarian", "nonveg"].map(d => <option key={d}>{d}</option>)}</select>
      <select className={box} name="city" aria-label="City">{["Hyderabad", "Bengaluru", "Pune", "Chennai", "Mumbai", "Delhi"].map(d => <option key={d}>{d}</option>)}</select>
      <input className={box} name="allergens" placeholder="Allergens, e.g. peanuts, dairy" aria-label="Allergens" />
      <input className={box} name="budget" type="number" defaultValue={500} min={1} aria-label="Budget in rupees" />
      <button className={btn} value="login">Log in</button>
      <button className={btn} value="signup">Sign up</button>
      {alert}
    </form>
  );

  return (
    <main className="mx-auto grid max-w-5xl gap-6 p-4 md:grid-cols-[1fr_20rem]">
      <section className="grid content-start gap-2">
        <h1 className="font-display text-3xl font-extrabold">{menu ? menu.restaurant.name : "Restaurants"}</h1>
        {alert}
        {menu ? <>
          <button className="text-left underline" onClick={() => setMenu(null)}>Back to restaurants</button>
          {menu.dishes.map((d: any) => (
            <div key={d.id} className={`${box} flex justify-between gap-2`}>
              <span>{d.name}<br />₹{d.price}</span>
              <button className={btn} onClick={() => setQty(d.id, (cart.items.find((i: any) => i.dish_id === d.id)?.quantity ?? 0) + 1)}>Add</button>
            </div>
          ))}
        </> : list.map(r => (
          <button key={r.id} className={`${box} text-left`} onClick={() => run(async () => setMenu(await call(`/restaurants/${r.id}/menu`)))}>
            <b>{r.name}</b><br />{r.cuisine} · ★ {r.rating}{!r.is_open && " · Closed"}
          </button>
        ))}
      </section>
      <aside className={`${box} self-start md:sticky md:top-4`}>
        <h2 className="font-display text-2xl font-bold">Your tiffin</h2>
        {cart.items.map((i: any) => (
          <div key={i.dish_id} className="flex items-center justify-between gap-2 border-b py-2">
            <span>{i.name}</span>
            <span className="whitespace-nowrap">
              <button className="px-2" aria-label={`Remove one ${i.name}`} onClick={() => setQty(i.dish_id, i.quantity - 1)}>−</button>
              {i.quantity}
              <button className="px-2" aria-label={`Add one ${i.name}`} onClick={() => setQty(i.dish_id, i.quantity + 1)}>+</button>
            </span>
          </div>
        ))}
        <p className="my-2 font-bold">Total ₹{cart.subtotal}</p>
        {cart.items.length > 0 && !preview && <button className={btn} onClick={() => run(async () => setPreview(await call("/orders/preview", "POST")))}>Preview order</button>}
        {preview && <div className="grid gap-2">
          <p>{preview.restaurant}: ₹{preview.total}, about {preview.eta_minutes} min</p>
          {preview.over_budget && <p className="text-chilli">This is over your budget.</p>}
          {preview.needs_high_value_confirmation && <label><input type="checkbox" id="high" /> I confirm an order above ₹2,000</label>}
          <button className={btn} onClick={() => run(async () => {
            const confirm_high_value = (document.getElementById("high") as HTMLInputElement | null)?.checked ?? false;
            setOrder(await call("/orders", "POST", { confirmation_id: preview.confirmation_id, confirm_high_value }));
            setPreview(null); setCart({ items: [], subtotal: 0 });
          })}>Confirm order</button>
        </div>}
        {order && <div className="mt-3 grid gap-2" role="status">
          <b>Order {order.status}</b>
          <button className="underline" onClick={() => run(async () => setOrder(await call(`/orders/${order.order_id}`)))}>Refresh status</button>
          <button className="underline" onClick={() => run(async () => setOrder(await call(`/orders/${order.order_id}/cancel`, "POST")))}>Cancel order</button>
        </div>}
        <button className="mt-4 underline" onClick={() => { sessionStorage.clear(); location.reload(); }}>Log out</button>
      </aside>
    </main>
  );
}
