"""Downloads freely licensed food photos from Wikimedia Commons and records credits."""
import html, json, re, time, urllib.parse, urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / "frontend/public/photos"
out.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "TwiggyGenie/1.0 (student project)"}
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()

def find(term):
    query = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{term} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 10,
        "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 500})
    pages = json.loads(get("https://commons.wikimedia.org/w/api.php?" + query)).get("query", {}).get("pages", {})
    for page in sorted(pages.values(), key=lambda p: p["index"]):
        info = page["imageinfo"][0]
        licence = info["extmetadata"].get("LicenseShortName", {}).get("value", "")
        if info["mime"] == "image/jpeg" and re.match("CC0|CC BY|Public", licence, re.I):
            return info, licence

dishes = json.loads((root / "data/dataset/dishes.json").read_text(encoding="utf-8-sig"))
terms = {slug(n): n for n in sorted({re.sub(r"\s*\(.*?\)", "", d["name"]) for d in dishes})}
for cuisine, term in {"Seafood": "fish curry", "Biryani": "biryani", "South Indian": "masala dosa",
        "North Indian": "north indian thali", "Chinese": "hakka noodles", "Street Food": "pani puri",
        "Healthy": "vegetable salad bowl", "Desserts": "gulab jamun"}.items():
    terms[slug(cuisine)] = term

saved = out / "credits.json"
credits = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else {}
for name, term in terms.items():
    if (out / f"{name}.jpg").exists():
        continue
    try:
        found = find(term)
        if not found:
            print("no photo:", name)
            continue
        info, licence = found
        (out / f"{name}.jpg").write_bytes(get(info["thumburl"]))
        author = re.sub("<.*?>", "", info["extmetadata"].get("Artist", {}).get("value", "Unknown"))
        credits[name] = [html.unescape(author).strip(), licence, info["descriptionurl"]]
        saved.write_text(json.dumps(credits), encoding="utf-8")
        print("saved:", name)
    except Exception as error:
        print("failed:", name, error)
    time.sleep(8)

items = "".join(f'<li>{html.escape(n)}: {html.escape(a)}, {html.escape(l)}, <a href="{html.escape(u)}">source</a></li>'
                for n, (a, l, u) in sorted(credits.items()))
(out / "credits.html").write_text(f'<meta charset="utf-8"><h1>Photo credits</h1><p>Illustrations only. Resized by Wikimedia.</p><ul>{items}</ul>', encoding="utf-8")








