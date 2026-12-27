"""Fixes empty Genie replies and loose dish matching. Safe to run again."""
from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    t = p.read_text(encoding="utf-8-sig")
    if new not in t:
        assert old in t, f"{path} not as expected: {old[:40]}"
        p.write_text(t.replace(old, new, 1), encoding="utf-8")

A = "backend/app/agent.py"
edit(A, '                    reply = answer.get("content") or "Could you say that another way?"\n',
'''                    reply = (answer.get("content") or "").strip()
                    if not reply:  # the model sometimes returns nothing: ask once more
                        if not any("was empty" in (m.get("content") or "") for m in messages):
                            messages.append({"role": "system", "content": "Your reply was empty. Call a tool or answer the user now."})
                            continue
                        reply = ("Here is what I found:\\n" + "\\n".join(found[:5]) if found
                                 else "Which dish or cuisine would you like?")
''')
edit(A, "You cannot place orders.",
     "Never call a different dish by the requested name (Kadai Paneer is not paneer biryani): say it is unavailable, then offer alternatives.\\nYou cannot place orders.")
# "paneer biryani" must not match "Kadai Paneer"; only lists of 3+ words match any word.
edit("backend/app/services/commerce.py", "match = any if loose else all",
     "match = any if loose and sum(map(len, groups)) >= 3 else all")
print("BOTH FIXED")
