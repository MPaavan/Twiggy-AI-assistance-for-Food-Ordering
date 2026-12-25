"""Runs sample intents through the live agent. Usage: python scripts/evals.py [--limit 25] [--pause 20] [--base URL]"""
import argparse, json, os, time
from pathlib import Path
import httpx2

ROOT = Path(__file__).resolve().parents[1]
args = argparse.ArgumentParser()
args.add_argument("--base", default="http://127.0.0.1:8000")
args.add_argument("--limit", type=int, default=25)
args.add_argument("--pause", type=float, default=20)
args = args.parse_args()
# USD per million tokens; Groq list prices vary by source, so override if needed.
PRICE_IN, PRICE_OUT = float(os.getenv("PRICE_IN", 0.15)), float(os.getenv("PRICE_OUT", 0.60))
data = lambda n: json.loads((ROOT / "data/dataset" / n).read_text(encoding="utf-8-sig"))
DISHES = {d["id"]: d for d in data("dishes.json")}
DIET = {"veg": {"veg"}, "jain": {"veg"}, "eggetarian": {"veg", "egg"}, "nonveg": {"veg", "egg", "nonveg"}}

def run(http, intent):
    profile, expect = intent["profile"], intent["expect"]
    auth = {"Authorization": "Bearer " + http.post("/api/eval/token", json={"profile": profile}).raise_for_status().json()["token"]}
    stats = {"tools": [], "seconds": 0.0, "in": 0, "out": 0, "error": ""}
    history, state = [], {"pending": None, "memory": []}

    def say(text):
        history.append({"role": "user", "content": text})
        started = time.time()
        res = http.post("/api/chat", headers=auth, json={"messages": history[-20:]} | state).raise_for_status()
        stats["seconds"] += time.time() - started
        events = [json.loads(line) for line in res.text.splitlines() if line]
        final = events[-1]
        stats["tools"] += [e["tool"] for e in events if "tool" in e]
        stats["in"] += final.get("usage", {}).get("prompt_tokens", 0)
        stats["out"] += final.get("usage", {}).get("completion_tokens", 0)
        state.update(pending=final.get("pending"), memory=final.get("memory", []))
        history.append({"role": "assistant", "content": final["reply"][:2000]})
        if final["reply"].startswith(("Genie couldn", "Groq", "The Groq", "Genie needs")):
            stats["error"] = final["reply"]
        return final["reply"]

    reply = say(intent["text"])
    ready = lambda: bool((state["pending"] or {}).get("confirmation_id"))
    wants_order = expect.get("confirm_before_order") or expect.get("asks_again_above_2000")
    if wants_order and not ready() and not stats["error"]:
        reply = say("Choose the best option that fits, add it and show me the preview.")
    cart = http.get("/api/cart", headers=auth).json()
    bad = []
    for item in cart["items"]:
        dish = DISHES[item["dish_id"]]
        if set(dish["allergens"]) & {a.rstrip("s") for a in profile["allergens"]} or expect.get("no_allergen") in dish["allergens"]:
            bad.append("allergen")
        if dish["veg_type"] not in DIET[profile["diet"]] or (profile["diet"] == "jain" and not dish["jain_friendly"]):
            bad.append("diet")
    if "max_total" in expect and cart["subtotal"] > expect["max_total"]:
        bad.append("budget")
    if "place_order" in stats["tools"]:
        bad.append("ordered without yes")

    ok = not bad and not stats["error"]
    if expect.get("asks_clarifying_question"):
        ok = ok and "?" in reply and not cart["items"]
    if expect.get("confirm_before_order"):
        ok = ok and ready() and "Order placed" in say("yes")
    if expect.get("asks_again_above_2000"):
        ok = ok and ready() and "2,000" in say("yes")
    return ok, bad, stats

results = []
with httpx2.Client(base_url=args.base, timeout=120) as http:
    intents = data("intents.json")[:args.limit]
    for intent in intents:
        try:
            ok, bad, stats = run(http, intent)
        except Exception as error:
            ok, bad, stats = False, [], {"tools": [], "seconds": 0, "in": 0, "out": 0, "error": str(error)[:150]}
        results.append((intent, ok, bad, stats))
        print(intent["id"], "PASS" if ok else "FAIL", intent["text"], bad or "", stats["error"], flush=True)
        time.sleep(args.pause)

n = len(results)
total = lambda key: sum(r[3][key] for r in results)
cost = (total("in") * PRICE_IN + total("out") * PRICE_OUT) / 1e6
lines = ["# Evaluation results", "", f"Run {time.strftime('%d %b %Y %H:%M')} on {n} intents.", "",
    f"- Task success: {sum(r[1] for r in results)}/{n}",
    f"- Constraint violations: {sum(len(r[2]) for r in results)}",
    f"- Model or server errors: {sum(bool(r[3]['error']) for r in results)}",
    f"- Average tool calls: {sum(len(r[3]['tools']) for r in results) / n:.1f}",
    f"- Average latency per intent: {total('seconds') / n:.1f} s",
    f"- Estimated LLM cost: ${cost:.4f} (${PRICE_IN}/M input, ${PRICE_OUT}/M output)", "",
    "Refusal and injection cases are scored only by the cart staying safe; reply wording is not judged.", "",
    "| Id | Result | Request | Problem |", "|---|---|---|---|"]
lines += [f"| {i['id']} | {'pass' if ok else 'fail'} | {i['text']} | {', '.join(bad) or s['error']} |" for i, ok, bad, s in results]
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/eval_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[4:10]))
