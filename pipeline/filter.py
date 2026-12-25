"""Step 2: keep items that could be about shared expenses. Broad on purpose: the classifier rejects the rest.
For Google Pay an item must mention splitting or groups; for split apps every item of 5+ words is kept."""
import json, re, sys
PAY = re.compile(r"\b(split|splits|splitting|spilt|splitwise|settle up|group|groups|flatmates?|roommates?|owes?|shared? expenses?)\b", re.I)
HN = re.compile(r"split(ting|wise| (the )?(bill|cost|expens|rent))|settl|\bowe[sd]?\b|shared expense", re.I)
d = json.load(open(sys.argv[1])); out, seen = [], set()
for r in d["items"]:
    t = r["text"]; k = re.sub(r"\W+", "", t.lower())[:200]
    if k in seen: continue
    seen.add(k)
    if r["product"] in ("Google Pay",): ok = bool(PAY.search(t))
    elif r["source"] == "App Store India": ok = len(t.split()) >= 5
    else: ok = bool(HN.search(t))
    if ok: out.append(r)
json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
from collections import Counter
print(len(d["items"]), "->", len(out), Counter(r["product"] or r["source"] for r in out))
