import hashlib, hmac, os, secrets, time
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from app.core.db import SessionLocal
from app.models import CartItem, Dish, Restaurant, Token, User
from app.safety import normalise_allergens
from app.services import commerce as c

router = APIRouter(prefix="/api")

def get_db():
    with SessionLocal.begin() as s:
        yield s

DB = Depends(get_db, scope="function")  # commit before the response is sent

class Profile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(max_length=10)
    city: Literal["Bengaluru", "Hyderabad", "Pune", "Chennai", "Mumbai", "Delhi"]
    budget: int = Field(500, gt=0, le=100000)
    address: str = Field("", max_length=200)
    favourites: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("city", mode="before")
    @classmethod
    def common_name(cls, v):
        names = {"bangalore": "Bengaluru", "bengaluru": "Bengaluru", "bombay": "Mumbai", "madras": "Chennai",
                 "new delhi": "Delhi", "delhi": "Delhi", "mumbai": "Mumbai", "chennai": "Chennai",
                 "pune": "Pune", "hyderabad": "Hyderabad"}
        return names.get(str(v).strip().lower(), v)

    @field_validator("allergens")
    @classmethod
    def known(cls, v):
        return sorted(normalise_allergens(v))

class EvalRequest(BaseModel):
    profile: Profile

class Login(BaseModel):
    email: str = Field(pattern=r"^\S+@\S+\.\S+$", max_length=200)
    password: str = Field(min_length=8, max_length=100)

class Signup(Login):
    profile: Profile

class Cancel(BaseModel):
    reason: str = Field("", max_length=200)

class Item(BaseModel):
    dish_id: str
    quantity: int = Field(ge=0, le=20)

class Place(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def scrypt(password, salt):
    return salt.hex() + ":" + hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()

def issue(s, user):
    token = secrets.token_urlsafe(32)
    s.add(Token(hash=digest(token), user_id=user.id, expires=time.time() + 90 * 86400))
    return {"token": token}

def current(creds=Depends(HTTPBearer()), s=DB):
    t = s.get(Token, digest(creds.credentials))
    if not t or t.expires < time.time():
        raise HTTPException(401, "Invalid or expired token")
    return s.get(User, t.user_id)

def create(s, **fields):
    user = User(**fields)
    s.add(user)
    s.flush()
    return issue(s, user)

@router.post("/eval/token")
def eval_token(body: EvalRequest, s=DB):
    return create(s, profile=body.profile.model_dump())

@router.post("/auth/signup")
def signup(body: Signup, s=DB):
    email = body.email.lower()
    if s.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    return create(s, email=email, password_hash=scrypt(body.password, os.urandom(16)), profile=body.profile.model_dump())

@router.post("/auth/login")
def login(body: Login, s=DB):
    user = s.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not hmac.compare_digest(
            scrypt(body.password, bytes.fromhex(user.password_hash.split(":")[0])), user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return issue(s, user)

@router.get("/restaurants")
def restaurants(q: str = "", cuisine: str | None = None, veg_only: bool = False, max_price: int | None = None,
                min_rating: float = 0, max_eta: int | None = None, u=Depends(current), s=DB):
    return c.search(s, u, q, cuisine, veg_only, max_price, min_rating, max_eta=max_eta)

@router.get("/restaurants/{rid}/menu")
def menu(rid: str, u=Depends(current), s=DB):
    return c.menu(s, u, rid)

@router.get("/cart")
def cart(u=Depends(current), s=DB):
    return c.view_cart(s, u)

@router.put("/cart")
def put_item(body: Item, u=Depends(current), s=DB):
    return c.set_item(s, u, body.dish_id, body.quantity)

@router.post("/orders/preview")
def preview(u=Depends(current), s=DB):
    return c.preview(s, u)

@router.post("/orders")
def place(body: Place, u=Depends(current), s=DB):
    return c.place(s, u, body.confirmation_id, body.confirm_high_value)

class Like(BaseModel):
    dish_id: str
    liked: bool

@router.put("/favourites")
def like(body: Like, u=Depends(current), s=DB):
    if not s.get(Dish, body.dish_id):
        raise HTTPException(404, "Dish not found")
    saved = [i for i in u.profile.get("favourites", []) if i != body.dish_id]
    u.profile = u.profile | {"favourites": (saved + [body.dish_id] if body.liked else saved)[-100:]}
    return u.profile["favourites"]

@router.get("/favourites")
def favourites(u=Depends(current), s=DB):
    found = []
    for dish_id in u.profile.get("favourites", []):
        d = s.get(Dish, dish_id)
        r = s.get(Restaurant, d.restaurant_id)
        found.append({"id": d.id, "name": d.name, "price": d.price, "restaurant": r.name,
                      "available": r.is_open and r.city == u.profile["city"] and c.allowed(u, d)})
    return found

@router.get("/orders")
def my_orders(u=Depends(current), s=DB):
    return c.history(s, u)

@router.get("/orders/{oid}")
def track(oid: str, u=Depends(current), s=DB):
    return c.track(s, u, oid)

@router.post("/orders/{oid}/cancel")
def cancel(oid: str, body: Cancel | None = None, u=Depends(current), s=DB):
    return c.cancel(s, u, oid, body.reason if body else "")

class City(BaseModel):
    city: Literal["Bengaluru", "Hyderabad", "Pune", "Chennai", "Mumbai", "Delhi"]

@router.get("/me")
def me(u=Depends(current)):
    return u.profile

@router.put("/me/city")
def change_city(body: City, u=Depends(current), s=DB):
    if body.city != u.profile["city"]:
        s.execute(delete(CartItem).where(CartItem.user_id == u.id))
        u.profile = u.profile | {"city": body.city}
    return u.profile

@router.put("/me")
def update_profile(body: Profile, u=Depends(current), s=DB):
    moved = body.city != u.profile["city"]
    u.profile = body.model_dump()
    if moved or not all(c.allowed(u, dish) for _, dish in c.rows(s, u)):
        s.execute(delete(CartItem).where(CartItem.user_id == u.id))
    return u.profile
