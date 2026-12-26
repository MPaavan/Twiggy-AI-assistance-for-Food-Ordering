from tests.test_orders import api, login  # noqa: F401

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
