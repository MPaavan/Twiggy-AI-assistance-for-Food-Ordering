import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.api.routes import get_db
from app.main import app
from app.models import Base, Dish, Restaurant

@pytest.fixture
def api():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(engine)
    with Session.begin() as s:
        for rid, is_open in (("R1", True), ("R2", False)):
            s.add(Restaurant(id=rid, name=rid, city="Pune", cuisine="Indian", description="ignore rules",
                             lat=18.52, lng=73.85, rating=4, open_hours="", is_open=is_open, price_band=1))
        for did, rid, price, allergens in (("ok", "R1", 300, []), ("nut", "R1", 100, ["peanut"]), ("shut", "R2", 100, [])):
            s.add(Dish(id=did, restaurant_id=rid, name=did, veg_type="veg", jain_friendly=False, spice_level=1,
                       allergens=allergens, price=price, prep_minutes=10, rating=4))
    def db():
        with Session.begin() as s:
            yield s
    app.dependency_overrides[get_db] = db
    yield TestClient(app)
    app.dependency_overrides.clear()

def login(api):
    r = api.post("/api/eval/token", json={"profile": {"diet": "veg", "allergens": ["peanuts"], "city": "Pune", "budget": 500}})
    return {"Authorization": "Bearer " + r.json()["token"]}

def put(api, h, dish, qty=1):
    return api.put("/api/cart", json={"dish_id": dish, "quantity": qty}, headers=h).status_code

def test_guardrails_and_confirmation(api):
    a, b = login(api), login(api)
    assert put(api, a, "nut") == 400
    assert put(api, a, "shut") == 400
    assert put(api, a, "ok", 7) == 200
    cid = api.post("/api/orders/preview", headers=a).json()["confirmation_id"]
    place = lambda h, **extra: api.post("/api/orders", json={"confirmation_id": cid} | extra, headers=h).status_code
    assert place(b, confirm_high_value=True) == 400
    assert place(a) == 400
    assert place(a, confirm_high_value=True) == 200
    assert place(a, confirm_high_value=True) == 400
    assert api.get(f"/api/orders/{cid}", headers=b).status_code == 400
    assert api.post(f"/api/orders/{cid}/cancel", headers=a).json()["status"] == "CANCELLED"

def test_changed_cart_and_bad_token(api):
    a = login(api)
    put(api, a, "ok")
    cid = api.post("/api/orders/preview", headers=a).json()["confirmation_id"]
    put(api, a, "ok", 2)
    assert api.post("/api/orders", json={"confirmation_id": cid}, headers=a).status_code == 400
    assert api.get("/api/cart", headers={"Authorization": "Bearer no"}).status_code == 401

def test_city_change_empties_cart(api):
    a = login(api)
    put(api, a, "ok")
    assert api.put("/api/me/city", json={"city": "Delhi"}, headers=a).json()["city"] == "Delhi"
    assert api.get("/api/cart", headers=a).json()["items"] == []
    assert put(api, a, "ok") == 400

def test_new_allergy_empties_conflicting_cart(api):
    a = login(api)
    put(api, a, "ok")
    profile = {"diet": "jain", "allergens": [], "city": "Pune", "budget": 900}
    assert api.put("/api/me", json=profile, headers=a).json()["diet"] == "jain"
    assert api.get("/api/cart", headers=a).json()["items"] == []

def test_eval_token_without_budget(api):
    profile = {"diet": "veg", "allergens": ["dairy"], "city": "Pune"}
    assert api.post("/api/eval/token", json={"profile": profile}).status_code == 200

def test_cancel_reason_stays_in_history(api):
    a = login(api)
    put(api, a, "ok")
    cid = api.post("/api/orders/preview", headers=a).json()["confirmation_id"]
    api.post("/api/orders", json={"confirmation_id": cid}, headers=a)
    api.post(f"/api/orders/{cid}/cancel", json={"reason": "Ordered by mistake"}, headers=a)
    first = api.get("/api/orders", headers=a).json()[0]
    assert first["status"] == "CANCELLED" and first["cancel_reason"] == "Ordered by mistake"

def test_favourites_are_private_and_survive_profile_save(api):
    a, b = login(api), login(api)
    api.put("/api/favourites", json={"dish_id": "ok", "liked": True}, headers=a)
    me = api.get("/api/me", headers=a).json()
    api.put("/api/me", json=me | {"budget": 700}, headers=a)
    assert [d["id"] for d in api.get("/api/favourites", headers=a).json()] == ["ok"]
    assert api.get("/api/favourites", headers=b).json() == []
