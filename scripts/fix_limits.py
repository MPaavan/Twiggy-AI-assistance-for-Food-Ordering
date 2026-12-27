"""Makes Genie and the evaluation wait out Groq's per-minute limit. Safe to run again."""
from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    t = p.read_text(encoding="utf-8-sig")
    if new not in t:
        assert old in t, f"{path} not as expected: {old[:40]}"
        p.write_text(t.replace(old, new, 1), encoding="utf-8")

A = "backend/app/agent.py"
edit(A, "models = [settings.groq_model, settings.groq_fallback_model]\n",
        "models = [settings.groq_model, settings.groq_fallback_model] * 2  # second round follows a wait\n")
edit(A, '''            except httpx2.HTTPError:
                if attempt == len(models) - 1:
                    raise
''', '''            except httpx2.HTTPError as error:
                if attempt == len(models) - 1:
                    raise
                if attempt == 1:  # both models failed
                    headers = getattr(getattr(error, "response", None), "headers", {})
                    await asyncio.sleep(min(float(headers.get("retry-after", 10)), 30))
''')

p = Path("scripts/evals.py")
t = p.read_text(encoding="utf-8-sig")
if "eval_cache" not in t:
    a, b = t.index("results = []\n"), t.index("n = len(results)")
    t = t[:a] + '''results = []
cache_file = ROOT / "docs/eval_cache.json"  # finished intents, so a later run can continue
cache_file.parent.mkdir(exist_ok=True)
cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
with httpx2.Client(base_url=args.base, timeout=180) as http:
    for intent in data("intents.json")[:args.limit]:
        key = str(intent["id"])
        if key in cache:
            results.append((intent, *cache[key]))
            continue
        for attempt in range(3):
            try:
                ok, bad, stats = run(http, intent)
            except Exception as error:
                ok, bad, stats = False, [], {"tools": [], "seconds": 0, "in": 0, "out": 0, "error": str(error)[:150]}
            if "limit" not in stats["error"]:
                break
            print("  rate limited, waiting 65 seconds", flush=True)
            time.sleep(65)
        if "limit" in stats["error"]:
            raise SystemExit("Groq's limit is still reached. Run the same command again later; finished intents are kept.")
        print(intent["id"], "PASS" if ok else "FAIL", intent["text"], bad or "", stats["error"], flush=True)
        results.append((intent, ok, bad, stats))
        if not stats["error"]:
            cache[key] = [ok, bad, stats]
            cache_file.write_text(json.dumps(cache), encoding="utf-8")
        time.sleep(args.pause)

''' + t[b:]
    t = t.replace('if "<!-- evals -->" in text:', 'if "<!-- evals -->" in text and args.limit >= 25:')
    t = t.replace('        return final["reply"]\n', '        stats["reply"] = final["reply"][:200]\n        return final["reply"]\n')
    t = t.replace('''stats["error"], flush=True)
        results.append''', '''stats["error"], flush=True)
        if not ok:
            print("   Genie said:", stats.get("reply", ""), flush=True)
        results.append''')
    p.write_text(t, encoding="utf-8")
p = Path("scripts/evals.py")
t = p.read_text(encoding="utf-8-sig")
if "results.json" not in t:
    t = t.replace("n = len(results)", '''out = ROOT / "eval/results.json"  # id, request, passed, violations, tool calls, seconds, USD
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps([[i["id"], i["text"], ok, bad, len(s["tools"]), s["seconds"],
                            (s["in"] * PRICE_IN + s["out"] * PRICE_OUT) / 1e6] for i, ok, bad, s in results]), encoding="utf-8")
n = len(results)''', 1)
    p.write_text(t, encoding="utf-8")
print("RATE LIMITS HANDLED")
