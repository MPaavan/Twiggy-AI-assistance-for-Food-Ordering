"""3 photos per name word (Dosa, Biryani...). Vegetarian search terms only. Safe to run again."""
import html, json, re, time, urllib.parse, urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / "frontend/public/photos"
out.mkdir(parents=True, exist_ok=True)
TERMS = {"dosa": "masala dosa", "urban": "modern cafe interior", "tadka": "dal tadka", "sweet": "Indian sweets mithai",
         "chaat": "chaat", "spice": "Indian spices", "tiffin": "idli vada", "dragon": "Chinese restaurant interior",
         "masala": "paneer masala", "biryani": "vegetable biryani", "coastal": "appam", "royal": "palace restaurant interior",
         "desi": "Indian thali vegetarian", "green": "vegetable salad", "grill": "paneer tikka"}
saved = out / "credits.json"
credits = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else {}

def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "TwiggyGenie/1.0 (student project)"})
    for wait in (60, 120, 0):
        try:
            return urllib.request.urlopen(request, timeout=30).read()
        except Exception as error:
            if not wait:
                raise
            print("waiting", wait, "seconds:", error, flush=True)
            time.sleep(wait)

for word, term in TERMS.items():
    missing = [n for n in (1, 2, 3) if not (out / f"name-{word}-{n}.jpg").exists()]
    if not missing:
        continue
    try:
        query = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search",
            "gsrsearch": f"{term} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 20,
            "prop": "imageinfo", "iiprop": "url|extmetadata|mime", "iiurlwidth": 500})
        pages = json.loads(get("https://commons.wikimedia.org/w/api.php?" + query)).get("query", {}).get("pages", {})
        used = {entry[2] for entry in credits.values()}
        for page in sorted(pages.values(), key=lambda p: p["index"]):
            if not missing:
                break
            info = page["imageinfo"][0]
            licence = info["extmetadata"].get("LicenseShortName", {}).get("value", "")
            if info["mime"] != "image/jpeg" or info["descriptionurl"] in used or not re.match("CC0|CC BY|Public", licence, re.I):
                continue
            name = f"name-{word}-{missing[0]}"
            (out / f"{name}.jpg").write_bytes(get(info["thumburl"]))
            author = html.unescape(re.sub("<.*?>", "", info["extmetadata"].get("Artist", {}).get("value", "Unknown"))).strip()
            credits[name] = [author, licence, info["descriptionurl"]]
            saved.write_text(json.dumps(credits), encoding="utf-8")
            missing.pop(0)
            print("saved:", name, flush=True)
            time.sleep(6)
    except Exception as error:
        print("failed:", word, error)

items = "".join(f'<li>{html.escape(n)}: {html.escape(a)}, {html.escape(l)}, <a href="{html.escape(u)}">source</a></li>'
                for n, (a, l, u) in sorted(credits.items()))
(out / "credits.html").write_text(f'<meta charset="utf-8"><h1>Photo credits</h1><p>Illustrations only, not the listed restaurants. Resized by Wikimedia.</p><ul>{items}</ul>', encoding="utf-8")

app = root / "frontend/src/App.tsx"
text = app.read_text(encoding="utf-8-sig")
new = 'first={`name-${r.name.split(" ")[0].toLowerCase()}-${(Number(r.name.split(" ").pop()) % 3) + 1}`} />'
text, changed = re.subn(r"first=\{`place-.*?`\} />", lambda m: new, text)
if changed:
    app.write_text(text, encoding="utf-8")
print("CARDS USE NAME PHOTOS" if new in text else "App.tsx NOT CHANGED, send this line")
