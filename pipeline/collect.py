"""Step 1: gather. Uses only public feeds and APIs meant for programs; no logins, no page scraping.
  App Store  - Apple's public customer review feed, India storefront
  Play Store reviews are not collected here: they were copied by hand, see parse_play.py
Author names are dropped here, at collection. Usage: python collect.py ../data/raw.json"""
import json, sys, time, html, re, urllib.request, urllib.parse, datetime

APPS = {"Splitwise": 458023433}
log = []

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "feedback-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            import gzip; body = gzip.decompress(body)
    time.sleep(0.7)
    return json.loads(body)

def clean(s):
    s = re.sub(r"<p>|<br\s*/?>|</p>", "\n", s or "")
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()

def attempt(name, fn):
    try:
        rows = fn(); log.append({"source": name, "fetched": len(rows)}); return rows
    except Exception as e:
        log.append({"source": name, "fetched": 0, "error": str(e)}); return []

def appstore(app, aid, sort):
    rows = []
    for p in range(1, 11):
        d = get(f"https://itunes.apple.com/in/rss/customerreviews/page={p}/id={aid}/sortby={sort}/json")
        es = d["feed"].get("entry", [])
        es = [es] if isinstance(es, dict) else es
        es = [e for e in es if "im:rating" in e]
        if not es: break
        for e in es:
            rows.append({"id": "as-" + e["id"]["label"], "source": "App Store India", "product": app,
              "rating": int(e["im:rating"]["label"]), "date": e.get("updated", {}).get("label", "")[:10],
              "text": e["title"]["label"] + ". " + e["content"]["label"],
              "url": f"https://apps.apple.com/in/app/id{aid}?see-all=reviews"})
    return rows

if __name__ == "__main__":
    rows = []
    for a, i in APPS.items():
        for s in ("mostrecent", "mosthelpful"):
            rows += attempt(f"App Store India / {a} / {s}", lambda: appstore(a, i, s))
    uniq = {r["id"]: r for r in rows}
    json.dump({"collected": str(datetime.date.today()), "log": log, "items": list(uniq.values())}, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
    for l in log: print(l)
    print("unique", len(uniq))
