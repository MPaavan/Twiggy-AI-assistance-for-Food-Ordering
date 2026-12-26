"""Shared-link group orders. Each person's diet and allergies apply to what they add."""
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
