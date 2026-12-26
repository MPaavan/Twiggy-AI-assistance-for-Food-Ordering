import json
from contextlib import contextmanager
from fastapi.testclient import TestClient
from app import agent, mcp_server
from app.api.routes import get_db
from app.main import app
from tests.test_orders import api, login, put  # noqa: F401

def call(name, **args):
    return {"tool_calls": [{"id": name, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}

def test_genie_orders_only_after_yes(api, monkeypatch):
    db = app.dependency_overrides[get_db]

    class Sessions:
        begin = staticmethod(contextmanager(db))
        def __enter__(self):
            self.cm = contextmanager(db)()
            return self.cm.__enter__()
        def __exit__(self, *error):
            return self.cm.__exit__(*error)

    steps = [call("place_order", confirmation_id="x"), call("preview_order"), {"content": "Say yes to order."}]
    offered = []

    async def fake(messages, tools):
        offered.extend(t["function"]["name"] for t in tools)
        return steps.pop(0)

    monkeypatch.setattr(mcp_server, "SessionLocal", Sessions)
    monkeypatch.setattr(agent, "llm", fake)
    monkeypatch.setattr(agent.settings, "groq_api_key", "test")
    with TestClient(app) as client:
        headers = login(client)
        put(client, headers, "ok")

        def say(text, **extra):
            body = {"messages": [{"role": "user", "content": text}]} | extra
            return json.loads(client.post("/api/chat", json=body, headers=headers).text.splitlines()[-1])

        first = say("order it now")
        assert "place_order" not in offered and first["pending"]
        assert client.get("/api/cart", headers=headers).json()["items"]
        assert "Order placed" in say("yes", pending=first["pending"])["reply"]

def test_preferences_change_only_after_yes(api, monkeypatch):
    db = app.dependency_overrides[get_db]

    class Sessions:
        begin = staticmethod(contextmanager(db))
        def __enter__(self):
            self.cm = contextmanager(db)()
            return self.cm.__enter__()
        def __exit__(self, *error):
            return self.cm.__exit__(*error)

    steps = [call("change_preferences", diet="nonveg"), {"content": "Reply yes."}]

    async def fake(messages, tools):
        return steps.pop(0)

    monkeypatch.setattr(mcp_server, "SessionLocal", Sessions)
    monkeypatch.setattr(agent, "llm", fake)
    monkeypatch.setattr(agent.settings, "groq_api_key", "test")
    with TestClient(app) as client:
        headers = login(client)

        def say(text, **extra):
            body = {"messages": [{"role": "user", "content": text}]} | extra
            return json.loads(client.post("/api/chat", json=body, headers=headers).text.splitlines()[-1])

        first = say("I eat chicken now")
        assert client.get("/api/me", headers=headers).json()["diet"] == "veg"
        assert say("yes", pending=first["pending"])["changed"]
        me = client.get("/api/me", headers=headers).json()
        assert me["diet"] == "nonveg" and me["allergens"] == ["peanut"]

def test_city_applies_and_false_nothing_is_corrected(api, monkeypatch):
    db = app.dependency_overrides[get_db]

    class Sessions:
        begin = staticmethod(contextmanager(db))
        def __enter__(self):
            self.cm = contextmanager(db)()
            return self.cm.__enter__()
        def __exit__(self, *error):
            return self.cm.__exit__(*error)

    nothing = {"content": "No dishes are available."}
    steps = [call("change_preferences", city="Bangalore"), {"content": "Done."}, nothing, nothing]

    async def fake(messages, tools):
        return steps.pop(0)

    monkeypatch.setattr(mcp_server, "SessionLocal", Sessions)
    monkeypatch.setattr(agent, "llm", fake)
    monkeypatch.setattr(agent.settings, "groq_api_key", "test")
    with TestClient(app) as client:
        headers = login(client)

        def say(text):
            body = {"messages": [{"role": "user", "content": text}]}
            return json.loads(client.post("/api/chat", json=body, headers=headers).text.splitlines()[-1])

        assert say("deliver to Bangalore")["changed"]
        assert client.get("/api/me", headers=headers).json()["city"] == "Bengaluru"
        client.put("/api/me", headers=headers, json={"diet": "veg", "allergens": [], "city": "Pune", "budget": 500})
        assert "at R1" in say("what do you have")["reply"]

def test_yes_wording():
    for text in ["yes", "Yeah I want to proceed", "haan", "place the order"]:
        assert agent.YES.match(text), text
    for text in ["yes but make it two", "no", "don't place it", "what is on the menu"]:
        assert not agent.YES.match(text), text

def test_yes_in_indian_languages():
    for text in ["हाँ", "అవును", "ஆமா", "ಹೌದು", "avunu", "aama"]:
        assert agent.YES.match(text), text
    for text in ["వద్దు", "வேண்டாம்", "ಬೇಡ", "नहीं", "సరే కానీ వద్దు"]:
        assert not agent.YES.match(text), text

def test_invented_restaurants_are_replaced(api, monkeypatch):
    db = app.dependency_overrides[get_db]

    class Sessions:
        begin = staticmethod(contextmanager(db))
        def __enter__(self):
            self.cm = contextmanager(db)()
            return self.cm.__enter__()
        def __exit__(self, *error):
            return self.cm.__exit__(*error)

    fake_list = {"content": "1. Green Leaf Cafe - 15 min delivery"}
    steps = [fake_list, fake_list, call("show_restaurants", veg_only=True), {"content": "Shown."}]

    async def fake(messages, tools):
        return steps.pop(0)

    monkeypatch.setattr(mcp_server, "SessionLocal", Sessions)
    monkeypatch.setattr(agent, "llm", fake)
    monkeypatch.setattr(agent.settings, "groq_api_key", "test")
    with TestClient(app) as client:
        headers = login(client)

        def say():
            body = {"messages": [{"role": "user", "content": "veg restaurants"}]}
            return [json.loads(x) for x in client.post("/api/chat", json=body, headers=headers).text.splitlines()]

        assert "Green Leaf" not in say()[-1]["reply"]
        assert any(e.get("view", {}).get("ids") for e in say())

def test_streamed_chunks_become_one_message():
    import asyncio

    class Response:
        async def aiter_lines(self):
            chunks = [{"choices": [{"delta": {"content": "Hi "}}]}, {"choices": [{"delta": {"content": "there"}}]},
                      {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "1", "function": {"name": "view_cart", "arguments": "{"}}]}}]},
                      {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "}"}}]}}]}]
            for chunk in chunks:
                yield "data: " + json.dumps(chunk)
            yield "data: [DONE]"

    async def run():
        sink = asyncio.Queue()
        message = await agent.read_stream(Response(), sink)
        assert message["content"] == "Hi there" and sink.qsize() == 2
        assert message["tool_calls"][0]["function"] == {"name": "view_cart", "arguments": "{}"}

    asyncio.run(run())
