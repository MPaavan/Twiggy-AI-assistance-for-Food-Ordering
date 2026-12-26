"""Adds shared-link group ordering. Run once from the project folder; safe to repeat."""
from pathlib import Path

def write(path, text):
    Path(path).write_text(text, encoding="utf-8")

def edit(path, old, new):
    t = Path(path).read_text(encoding="utf-8-sig")
    if new not in t:
        assert old in t, f"{path} not as expected: {old[:40]}"
        write(path, t.replace(old, new, 1))

write("backend/app/groups.py", '''"""Shared-link group orders. Each person's diet and allergies apply to what they add."""
import secrets, time
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import ForeignKey, delete, select
from sqlalchemy.orm import Mapped, mapped_column
from app.api.routes import DB, current
from app.models import Base, Dish, Order, User
from app.services import commerce as c

class Group(Base):
    __tablename__ = "groups"
    code: Mapped[str] = mapped_column(primary_key=True)
    host_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    closed: Mapped[bool] = mapped_column(default=False)

class GroupItem(Base):
    __tablename__ = "group_items"
    code: Mapped[str] = mapped_column(ForeignKey("groups.code"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), primary_key=True)
    quantity: Mapped[int]

router = APIRouter(prefix="/api/groups")
name = lambda u: u.email.split("@")[0] if u.email else f"Guest {u.id}"

def find(s, code):
    group = s.get(Group, code)
    if not group or group.closed:
        raise c.Rejected("This group order is closed or does not exist")
    return group

def lines(s, code):
    return s.execute(select(GroupItem, Dish, User).join(Dish, Dish.id == GroupItem.dish_id)
                     .join(User, User.id == GroupItem.user_id).where(GroupItem.code == code)
                     .order_by(User.id, Dish.id)).all()

def view(s, user, code):
    group = find(s, code)
    menu = c.menu(s, user, group.restaurant_id)
    items = [{"dish_id": d.id, "name": d.name, "price": d.price, "quantity": i.quantity,
              "by": name(u), "mine": u.id == user.id} for i, d, u in lines(s, code)]
    return menu | {"code": code, "host": group.host_id == user.id, "items": items,
                   "subtotal": sum(x["price"] * x["quantity"] for x in items)}

def summary(s, host, code):
    group = find(s, code)
    if group.host_id != host.id:
        raise c.Rejected("Only the person who started the group can order")
    r = c.restaurant_for(s, host, group.restaurant_id)
    found = lines(s, code)
    if not found or not r.is_open:
        raise c.Rejected("The group cart is empty or the restaurant is closed")
    if not all(c.allowed(u, d) for _, d, u in found):
        raise c.Rejected("An item no longer fits its owner's diet or allergies")
    items = [{"dish_id": d.id, "name": d.name, "price": d.price, "quantity": i.quantity, "by": name(u)} for i, d, u in found]
    total = sum(x["price"] * x["quantity"] for x in items)
    return {"group": code, "items": items, "subtotal": total, "total": total, "restaurant": r.name,
            "eta_minutes": max(d.prep_minutes for _, d, _ in found) + c.travel(host, r),
            "over_budget": total > host.profile["budget"], "needs_high_value_confirmation": total > c.HIGH_VALUE}

def close(s, code):
    s.execute(delete(GroupItem).where(GroupItem.code == code))
    s.get(Group, code).closed = True

class Start(BaseModel):
    restaurant_id: str

class Item(BaseModel):
    dish_id: str
    quantity: int = Field(ge=0, le=20)

@router.post("")
def start(body: Start, u=Depends(current), s=DB):
    if not c.restaurant_for(s, u, body.restaurant_id).is_open:
        raise c.Rejected("Restaurant is closed")
    group = Group(code=secrets.token_urlsafe(8), host_id=u.id, restaurant_id=body.restaurant_id)
    s.add(group)
    return {"code": group.code}

@router.get("/{code}")
def show(code: str, u=Depends(current), s=DB):
    return view(s, u, code)

@router.put("/{code}/items")
def set_item(code: str, body: Item, u=Depends(current), s=DB):
    group = find(s, code)
    c.restaurant_for(s, u, group.restaurant_id)
    item = s.get(GroupItem, (code, u.id, body.dish_id))
    if body.quantity == 0:
        if item:
            s.delete(item)
    else:
        dish = s.get(Dish, body.dish_id)
        if not dish or dish.restaurant_id != group.restaurant_id:
            raise c.Rejected("That dish is not from this restaurant")
        if not c.allowed(u, dish):
            raise c.Rejected("This dish conflicts with your diet or allergens")
        if item:
            item.quantity = body.quantity
        else:
            s.add(GroupItem(code=code, user_id=u.id, dish_id=body.dish_id, quantity=body.quantity))
    s.flush()
    return view(s, u, code)

@router.post("/{code}/preview")
def preview(code: str, u=Depends(current), s=DB):
    order = Order(id=secrets.token_urlsafe(12), user_id=u.id, summary=summary(s, u, code), expires=time.time() + 300)
    s.add(order)
    return {"confirmation_id": order.id} | order.summary
''')

write("backend/migrations/versions/0003_groups.py", '''from alembic import op
from app.groups import Base

revision = "0003"
down_revision = "0002"
TABLES = ["groups", "group_items"]

def upgrade():
    op.get_bind()
    Base.metadata.create_all(op.get_bind(), tables=[Base.metadata.tables[t] for t in TABLES])

def downgrade():
    for t in reversed(TABLES):
        op.drop_table(t)
''')

S = "backend/app/services/commerce.py"
edit(S, "    if summarise(s, user) != order.summary:", '''    from app import groups  # imported here: groups builds on this module
    code = order.summary.get("group")
    if (groups.summary(s, user, code) if code else summarise(s, user)) != order.summary:''')
edit(S, "    s.execute(delete(CartItem).where(CartItem.user_id == user.id))\n    s.refresh(order)", '''    if code:
        groups.close(s, code)
    else:
        s.execute(delete(CartItem).where(CartItem.user_id == user.id))
    s.refresh(order)''')
edit("backend/app/main.py", "app.include_router(routes.router)\n", "app.include_router(routes.router)\napp.include_router(groups.router)\n")
edit("backend/app/main.py", "from app.services.commerce import Rejected", "from app.services.commerce import Rejected\nfrom app import groups")

write("backend/tests/test_groups.py", '''from tests.test_orders import api, login  # noqa: F401

def test_group_order(api):
    host, friend = login(api), login(api)
    code = api.post("/api/groups", json={"restaurant_id": "R1"}, headers=host).json()["code"]
    add = lambda h, dish: api.put(f"/api/groups/{code}/items", json={"dish_id": dish, "quantity": 1}, headers=h).status_code
    assert add(friend, "nut") == 400
    assert add(friend, "ok") == 200 and add(host, "ok") == 200
    assert api.post(f"/api/groups/{code}/preview", headers=friend).status_code == 400
    cid = api.post(f"/api/groups/{code}/preview", headers=host).json()["confirmation_id"]
    order = api.post("/api/orders", json={"confirmation_id": cid}, headers=host).json()
    assert order["status"] == "PLACED" and order["total"] == 600
    assert api.get(f"/api/groups/{code}", headers=friend).status_code == 400
''')

write("frontend/src/Group.tsx", '''import { useEffect, useState } from "react";
import { call } from "./services/api";

const card = "rounded-xl bg-white p-4 shadow-sm";
const btn = "rounded-lg bg-brand px-4 py-2 font-semibold text-white disabled:opacity-40";

export default function Group({ restaurants, done }: { restaurants: any[]; done: () => void }) {
  const [code, setCode] = useState(new URLSearchParams(location.search).get("group") ?? "");
  const [data, setData] = useState<any>(null);
  const [preview, setPreview] = useState<any>(null);
  const [pick, setPick] = useState("");
  const [high, setHigh] = useState(false);
  const [error, setError] = useState("");
  const run = (task: () => Promise<unknown>) => { setError(""); task().catch(e => setError(e.message)); };
  const open = (next: string) => { history.replaceState(null, "", next ? `/?group=${next}` : "/"); setCode(next); setData(null); setPreview(null); };
  useEffect(() => {
    if (!code) return;
    const load = () => call(`/groups/${code}`).then(setData).catch(e => setError(e.message));
    load();
    const timer = setInterval(load, 4000);
    return () => clearInterval(timer);
  }, [code]);
  const set = (dish_id: string, quantity: number) => run(async () => { setData(await call(`/groups/${code}/items`, "PUT", { dish_id, quantity })); setPreview(null); });
  const alert = error && <p role="alert" className="text-red-700">{error}</p>;

  if (!code) return (
    <div className={`${card} grid gap-3`}>
      <h1 className="text-3xl font-extrabold">Order together</h1>
      <p>Pick a restaurant, share the link, and friends add their own dishes.</p>
      <select className="rounded-lg border p-2" aria-label="Restaurant" value={pick} onChange={e => setPick(e.target.value)}>
        <option value="">Choose a restaurant</option>
        {restaurants.filter(r => r.is_open).map(r => <option key={r.id} value={r.id}>{r.name}</option>)}
      </select>
      <button className={btn} disabled={!pick} onClick={() => run(async () => open((await call("/groups", "POST", { restaurant_id: pick })).code))}>Start group order</button>
      {alert}
    </div>
  );
  if (!data) return <div className={card}>{alert || "Loading the group…"}<button className="ml-3 underline" onClick={() => open("")}>Leave</button></div>;
  const mine = (id: string) => data.items.find((i: any) => i.mine && i.dish_id === id)?.quantity ?? 0;
  return (
    <>
      <div className={`${card} grid gap-2`}>
        <h1 className="text-2xl font-extrabold">Group order at {data.restaurant.name}</h1>
        <button className={btn} onClick={() => navigator.clipboard.writeText(`${location.origin}/?group=${code}`)}>Copy invite link</button>
        {data.items.map((i: any) => (
          <p key={i.by + i.dish_id} className="flex justify-between gap-2 border-b py-1">
            <span>{i.by}: {i.quantity} × {i.name}</span>
            <span>₹{i.price * i.quantity} {i.mine && <button className="underline" onClick={() => set(i.dish_id, 0)}>Remove</button>}</span>
          </p>
        ))}
        <b>Total ₹{data.subtotal}</b>
        {data.host && !preview && data.items.length > 0 && <button className={btn} onClick={() => run(async () => setPreview(await call(`/groups/${code}/preview`, "POST")))}>Preview group order</button>}
        {preview && <>
          <p>₹{preview.total}, about {preview.eta_minutes} min</p>
          {preview.needs_high_value_confirmation && <label><input type="checkbox" checked={high} onChange={e => setHigh(e.target.checked)} /> I confirm an order above ₹2,000</label>}
          <button className={btn} onClick={() => run(async () => { await call("/orders", "POST", { confirmation_id: preview.confirmation_id, confirm_high_value: high }); open(""); done(); })}>Confirm order</button>
        </>}
        {!data.host && <p className="opacity-70">The host places the order.</p>}
        <button className="justify-self-start underline" onClick={() => open("")}>Leave group</button>
        {alert}
      </div>
      {data.dishes.map((d: any) => (
        <div key={d.id} className={`${card} flex justify-between gap-3`}>
          <span>{d.name}<br />₹{d.price}</span>
          <button className={btn} onClick={() => set(d.id, mine(d.id) + 1)}>{mine(d.id) ? `Add (${mine(d.id)})` : "Add"}</button>
        </div>
      ))}
    </>
  );
}
''')

A = "frontend/src/App.tsx"
edit(A, 'import Genie from "./Genie";\n', 'import Genie from "./Genie";\nimport Group from "./Group";\n')
edit(A, 'useState("Restaurants");', 'useState(new URLSearchParams(location.search).has("group") ? "Group" : "Restaurants");')
edit(A, '["Restaurants", "Cart", "Orders"]', '["Restaurants", "Cart", "Group", "Orders"]')
edit(A, '        {tab === "Orders" &&', '        {tab === "Group" && <section className="grid gap-3"><Group restaurants={list} done={() => setTab("Orders")} /></section>}\n        {tab === "Orders" &&')
print("GROUP ORDERING ADDED")
