"""Step 1b: turn Play Store reviews that a person copied by hand into stored posts. Nothing is fetched from Google.
Reviewer names, developer replies and "found helpful" lines are dropped.
Stars are not in the copied text. The reviews were pasted in five blocks, one per star filter, and the blocks are told
apart by the paste gaps (three blank lines) in the file; the 3-star block came separately in the chat message.
About 20 reviews state their own current rating in words ("changing to 1 star"). All but one agree with the block they sit in.
usage: parse_play.py <file with 5,4,2,1 star blocks> <file with 3 star block> data/play_raw.json"""
import json, re, sys
from datetime import datetime
D = re.compile(r"^\d{1,2} (January|February|March|April|May|June|July|August|September|October|November|December) 20\d\d\s*$")
END = re.compile(r"^(Did you find this helpful|[\d,]+ (person|people) found this)")
def parse(path):
    L = open(path, encoding="utf-8").read().replace("\r", "").split("\n"); idx = [i for i, l in enumerate(L) if D.match(l)]; out = []; block = 0
    for k, i in enumerate(idx):
        gap = 0
        while i-2-gap >= 0 and not L[i-2-gap].strip(): gap += 1
        body = []
        for l in L[i+1:(idx[k+1]-1 if k+1 < len(idx) else len(L))]:
            if END.match(l): break
            body.append(l)
        if L[i-1].strip() == "Splitwise": continue  # developer reply
        if out and gap >= 3: block += 1
        out.append((block, datetime.strptime(L[i].strip(), "%d %B %Y").strftime("%Y-%m-%d"), " ".join(" ".join(body).split())))
    return out
rows = [(n, {0: 5, 1: 4, 2: 2, 3: 1}[b], d, t) for n, (b, d, t) in enumerate(parse(sys.argv[1]), 3000)]
rows += [(n, 3, d, t) for n, (b, d, t) in enumerate(parse(sys.argv[2]), 4000)]
assert len({t for *_, t in rows}) == len(rows), "duplicate text"
URL = "https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile"
items = [{"id": f"ps-{n}", "source": "Play Store", "product": "Splitwise", "rating": s, "date": d, "text": t, "url": URL, "n": n} for n, s, d, t in rows]
json.dump(items, open(sys.argv[3], "w"), ensure_ascii=False, indent=1)
from collections import Counter; print(len(items), sorted(Counter(r["rating"] for r in items).items()))
