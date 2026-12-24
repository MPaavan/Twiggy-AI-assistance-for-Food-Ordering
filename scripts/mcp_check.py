"""Real MCP client run against a running backend: python scripts/mcp_check.py [base_url]"""
import asyncio, sys
import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"

async def main():
    profile = {"diet": "veg", "allergens": ["peanuts"], "city": "Pune", "budget": 500}
    async with httpx2.AsyncClient() as http:
        assert (await http.post(f"{BASE}/mcp", json={})).status_code == 401
        token = (await http.post(f"{BASE}/api/eval/token", json={"profile": profile})).json()["token"]
    async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http:
        async with Client(streamable_http_client(f"{BASE}/mcp", http_client=http)) as mcp:
            async def call(tool, **args):
                result = await mcp.call_tool(tool, args)
                print(tool, "error" if result.is_error else "ok")
                return result
            names = [t.name for t in (await mcp.list_tools()).tools]
            assert len(names) == 8, names
            places = (await call("search_restaurants")).structured_content["result"]
            rid = next(r["id"] for r in places if r["is_open"])
            dish = (await call("get_menu", restaurant_id=rid)).structured_content["dishes"][0]["id"]
            await call("add_to_cart", dish_id=dish)
            await call("view_cart")
            assert (await call("place_order", confirmation_id="made-up")).is_error
            cid = (await call("preview_order")).structured_content["confirmation_id"]
            order = (await call("place_order", confirmation_id=cid)).structured_content["order_id"]
            await call("track_order", order_id=order)
            assert (await call("cancel_order", order_id=order)).structured_content["status"] == "CANCELLED"
    print("MCP check passed")

asyncio.run(main())
