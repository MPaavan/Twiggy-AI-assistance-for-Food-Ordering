"""All business rules live here so REST and MCP share them."""
import math, re, secrets, time
from sqlalchemy import delete, select, update
from app.core.config import settings
from app.models import CartItem, Dish, Order, Restaurant
from app.safety import is_allowed

CITIES = {"Bengaluru": (12.9716, 77.5946), "Hyderabad": (17.385, 78.4867), "Pune": (18.5204, 73.8567),
          "Chennai": (13.0827, 80.2707), "Mumbai": (19.076, 72.8777), "Delhi": (28.6139, 77.209)}
HIGH_VALUE = 2000
# No dish is literally called "dessert", so category words need their own list.
DESSERTS = ("gulab jamun", "rasmalai", "chocolate brownie", "fruit custard", "peanut chikki")

class Rejected(Exception):
    pass

def allowed(user, dish):
    return is_allowed(dish, user.profile["diet"], user.profile["allergens"])

def restaurant_for(s, user, rid):
    r = s.get(Restaurant, rid)
    if not r or r.city != user.profile["city"]:
        raise Rejected("Restaurant not found in your city")
    return r

def public(r):  # description is untrusted and deliberately left out
    return {k: getattr(r, k) for k in ("id", "name", "cuisine", "rating", "price_band", "is_open", "open_hours")}

def wanted(d, text, loose):
    """Understands 'non veg', 'chicken or crab', and lists like 'chicken crab fish'."""
    text = text.lower()
    for phrase in ("non-veg", "non veg", "nonveg"):
        if phrase in text:
            if d.veg_type != "nonveg":
                return False
            text = text.replace(phrase, " ")
    text, mild = re.subn(r"\b(not spicy|less spicy|mild)\b", " ", text)
    text, spicy = re.subn(r"\bspicy\b", " ", text)
    text, dessert = re.subn(r"\b(desserts?|sweets?)\b", " ", text)
    if (mild and d.spice_level > 2) or (spicy and d.spice_level < 3):
        return False
    if dessert and not d.name.lower().startswith(DESSERTS):
        return False
    skip = {"any", "anything", "something", "some", "like", "item", "items", "dish", "dishes", "food", "and",
            "a", "light", "breakfast", "lunch", "dinner", "meal"}
    groups = [[w for w in g.split() if w not in skip] for g in text.replace(",", " or ").replace("/", " or ").split(" or ")]
    groups = [g for g in groups if g]
    match = any if loose else all
    return not groups or any(match(w in d.name.lower() for w in g) for g in groups)

def search(s, user, q="", cuisine=None, veg_only=False, max_price=None, min_rating=0, dish="", max_eta=None, loose=False):
    query = select(Restaurant).where(Restaurant.city == user.profile["city"], Restaurant.rating >= min_rating)
    if cuisine:
        query = query.where(Restaurant.cuisine.ilike(cuisine))
    if q:
        query = query.where(Restaurant.name.icontains(q, autoescape=True))
    found, used = [], {}
    for r in s.scalars(query.order_by(Restaurant.is_open.desc(), Restaurant.rating.desc())):
        dishes = s.scalars(select(Dish).where(Dish.restaurant_id == r.id))
        fits = [d for d in dishes if allowed(user, d) and (not veg_only or d.veg_type == "veg")
                and (max_price is None or d.price <= max_price) and wanted(d, dish, loose)]
        if max_eta is not None:  # every match must arrive in time, not just the quickest one
            fits = [d for d in fits if d.prep_minutes + travel(user, r) <= max_eta]
        eta = min((d.prep_minutes for d in fits), default=0) + travel(user, r)
        if fits and (max_eta is None or eta <= max_eta):
            names = sorted({d.name for d in fits})  # cover: a dish they serve, varied by restaurant
            start = sum(map(ord, r.id)) % len(names)
            cover = min(names[start:] + names[:start], key=lambda n: used.get(n.split(" (")[0], 0))  # least repeated
            used[cover.split(" (")[0]] = used.get(cover.split(" (")[0], 0) + 1
            best = sorted(fits, key=lambda d: (-d.rating, d.price))[:3]
            found.append(public(r) | {"cover": cover, "eta_minutes": eta,
                                      "matches": [{"id": d.id, "name": d.name, "price": d.price} for d in best]})
    if not found and dish and not loose:
        return search(s, user, q, cuisine, veg_only, max_price, min_rating, dish, max_eta, loose=True)
    return found

def menu(s, user, rid):
    r = restaurant_for(s, user, rid)
    dishes = s.scalars(select(Dish).where(Dish.restaurant_id == rid).order_by(Dish.name))
    return {"restaurant": public(r), "dishes": [
        {k: getattr(d, k) for k in ("id", "name", "price", "veg_type", "allergens", "spice_level")}
        for d in dishes if allowed(user, d)]}

def rows(s, user):
    return s.execute(select(CartItem, Dish).join(Dish, Dish.id == CartItem.dish_id)
                     .where(CartItem.user_id == user.id).order_by(Dish.id)).all()

def view_cart(s, user):
    items = [{"dish_id": d.id, "name": d.name, "price": d.price, "quantity": c.quantity} for c, d in rows(s, user)]
    return {"items": items, "subtotal": sum(i["price"] * i["quantity"] for i in items)}

def set_item(s, user, dish_id, quantity):
    """Sets the quantity; 0 removes the dish."""
    if not 0 <= quantity <= 20:
        raise Rejected("Quantity must be between 0 and 20")
    item = s.get(CartItem, (user.id, dish_id))
    if quantity == 0:
        if item:
            s.delete(item)
    else:
        dish = s.get(Dish, dish_id)
        if not dish:
            raise Rejected("Dish not found")
        if not restaurant_for(s, user, dish.restaurant_id).is_open:
            raise Rejected("Restaurant is closed")
        if not allowed(user, dish):
            raise Rejected("This dish conflicts with your diet or allergens")
        if any(d.restaurant_id != dish.restaurant_id for _, d in rows(s, user)):
            raise Rejected("Your cart has another restaurant's dishes. Remove them first")
        if item:
            item.quantity = quantity
        else:
            s.add(CartItem(user_id=user.id, dish_id=dish_id, quantity=quantity))
    s.flush()
    return view_cart(s, user)

def travel(user, r):
    lat, lng = CITIES[user.profile["city"]]
    return math.ceil(3 * 111 * math.hypot(r.lat - lat, (r.lng - lng) * math.cos(math.radians(lat))))

def summarise(s, user):
    lines = rows(s, user)
    if not lines:
        raise Rejected("Cart is empty")
    r = restaurant_for(s, user, lines[0][1].restaurant_id)
    if not r.is_open:
        raise Rejected("Restaurant is closed")
    if not all(allowed(user, d) for _, d in lines):
        raise Rejected("Cart conflicts with your diet or allergens")
    cart = view_cart(s, user)
    return cart | {"restaurant": r.name, "total": cart["subtotal"],
                   "eta_minutes": max(d.prep_minutes for _, d in lines) + travel(user, r),
                   "over_budget": cart["subtotal"] > user.profile["budget"],
                   "needs_high_value_confirmation": cart["subtotal"] > HIGH_VALUE}

def preview(s, user):
    order = Order(id=secrets.token_urlsafe(12), user_id=user.id, summary=summarise(s, user), expires=time.time() + 300)
    s.add(order)
    return {"confirmation_id": order.id} | order.summary

def own(s, user, oid):
    order = s.get(Order, oid)
    if not order or order.user_id != user.id:
        raise Rejected("Order not found")
    return order

def place(s, user, confirmation_id, confirm_high_value=False):
    order = own(s, user, confirmation_id)
    if order.placed_at or order.expires < time.time():
        raise Rejected("Confirmation already used or expired. Preview again")
    from app import groups  # imported here: groups builds on this module
    code = order.summary.get("group")
    if (groups.summary(s, user, code) if code else summarise(s, user)) != order.summary:
        raise Rejected("Cart or prices changed. Preview again")
    if order.summary["total"] > HIGH_VALUE and not confirm_high_value:
        raise Rejected("Order is above ₹2,000 and needs an extra confirmation")
    claimed = s.execute(update(Order).where(Order.id == order.id, Order.placed_at.is_(None))
                        .values(placed_at=time.time()))
    if claimed.rowcount != 1:
        raise Rejected("Confirmation already used")
    if code:
        groups.close(s, code)
    else:
        s.execute(delete(CartItem).where(CartItem.user_id == user.id))
    s.refresh(order)
    return track(s, user, order.id)

def track(s, user, order_id):
    o = own(s, user, order_id)
    if not o.placed_at:
        raise Rejected("Order not found")
    minutes, eta = (time.time() - o.placed_at) / 60 * settings.order_speed, o.summary["eta_minutes"]
    status = ("CANCELLED" if o.cancelled else "DELIVERED" if minutes >= eta else
              "OUT_FOR_DELIVERY" if minutes >= eta * 0.6 else "PREPARING" if minutes >= 4 else
              "ACCEPTED" if minutes >= 2 else "PLACED")
    return {"order_id": o.id, "status": status, **o.summary}

def history(s, user):
    found = s.scalars(select(Order).where(Order.user_id == user.id, Order.placed_at.is_not(None))
                      .order_by(Order.placed_at.desc()).limit(30))
    return [track(s, user, o.id) for o in found]

def cancel(s, user, order_id, reason=""):
    if track(s, user, order_id)["status"] not in ("PLACED", "ACCEPTED"):
        raise Rejected("This order can no longer be cancelled")
    order = own(s, user, order_id)
    order.cancelled = True
    order.summary = order.summary | {"cancel_reason": reason.strip()[:200]}
    s.flush()
    return track(s, user, order_id)
