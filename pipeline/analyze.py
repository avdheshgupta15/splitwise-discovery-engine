"""Step 4: count, correct for who writes reviews, and pick the hand-label set.
Correction: people who write reviews are unhappier than people who only tap a star. For each split app, reviews are
reweighted by star (weight = exp(k * stars)) with k chosen so the weighted average equals that app's public average
rating across ALL raters in India. It assumes writers and silent raters who gave the same star had similar reasons."""
import json, math, random, re, sys
from collections import Counter, defaultdict
C = json.load(open(sys.argv[1])); raw = json.load(open(sys.argv[2])); book = json.load(open(sys.argv[3])); FIX = json.load(open("pipeline/relabel.json"))["changes"]
P = json.load(open("data/play_labelled.json"))
for r in C + P:  # second-round corrections, see relabel.json
    if str(r["n"]) in FIX: r["theme"] = FIX[str(r["n"])][1]; r["second"] = ""
PUBLIC = {"Splitwise": (4.43051, 14102)}  # iTunes lookup, India, 24 Dec 2026
SPLIT = list(PUBLIC)
# star weights use every collected review of the app, not only the ones that mention splitting
W, bias = {}, {}
for a, (target, n) in PUBLIC.items():
    st = Counter(r["rating"] for r in raw["items"] if r["product"] == a)
    f = lambda k: sum(s*c*math.exp(k*s) for s, c in st.items())/sum(c*math.exp(k*s) for s, c in st.items())
    lo, hi = -5, 5
    for _ in range(80):
        m = (lo+hi)/2; lo, hi = (m, hi) if f(m) < target else (lo, m)
    z = sum(c*math.exp(lo*s) for s, c in st.items())/sum(st.values())
    for s in range(1, 6): W[a, s] = math.exp(lo*s)/z
    bias[a] = {"written": round(f(0), 2), "all": round(target, 2), "raters": n, "reviews": sum(st.values()), "weights": {s: round(W[a, s], 2) for s in range(1, 6)}}
G = [("Trip", r"\b(trips?|travel\w*|tours?|vacations?|holidays?|goa|road ?trip|umrah)\b"), ("Flatmates", r"\b(flat ?mates?|room ?mates?|roomies|bachelors?|apartment|sharing (a )?(flat|room)|\bpg\b|house ?mates?|mess)\b"),
     ("Couple", r"\b(wife|husband|girlfriend|boyfriend|partner|gf|couple)\b"), ("Family", r"\b(family|families|siblings)\b"), ("Colleagues", r"\b(colleagues?|co-?workers?|office|at work)\b"), ("Friends", r"\b(friends?|frnds?|college)\b")]
for r in C:
    r["groups"] = [g for g, p in G if re.search(p, r["text"], re.I)]
    r["w"] = W.get((r["product"], r["rating"]), 1.0)
names = [t["id"] for t in book["themes"]]
app = [r for r in C if r["product"] == "Splitwise"]  # percentages describe the chosen product only
def share(rows, ids, w): 
    t = sum(r["w"] if w else 1 for r in rows if r["theme"] in ids)
    return {i: round(100*sum(r["w"] if w else 1 for r in rows if r["theme"] == i)/t, 1) for i in ids}
barriers = [i for i in names if i not in ("SMOOTH", "TRACK", "NONE", "BATCH")]; core = [b for b in barriers if b != "PAYWALL"]
settle = core + ["BATCH", "SMOOTH"]
EV = "2023-11-01"  # paywall posts cluster after the daily limit appeared; compare before and after
def boot(rows, ids, reps=600):
    rows = [r for r in rows if r["theme"] in ids]; rnd = random.Random(1); acc = defaultdict(list)
    for _ in range(reps):
        s = [rnd.choice(rows) for _ in rows]; d = share(s, ids, True)
        for i in ids: acc[i].append(d[i])
    return {i: [round(sorted(v)[int(reps*.05)], 0), round(sorted(v)[int(reps*.95)], 0)] for i, v in acc.items()}
# Play Store: reviews were copied by star filter, so their star mix is chosen, not natural, and an "as written" share would mean
# nothing. Each star level is weighted to the mix it would have if Play Store writers had the same star shape as App Store
# writers, tilted until the average equals the public Play Store rating.
PLAY = (4.3, 193000)  # shown on the public store page, stored copy from October 2026
sh = Counter(r["rating"] for r in raw["items"] if r["product"] == "Splitwise")
def tilt(base, target):
    lo, hi = -5, 5
    for _ in range(80):
        m = (lo+hi)/2; v = {s: base[s]*math.exp(m*s) for s in range(1, 6)}
        lo, hi = (m, hi) if sum(s*x for s, x in v.items())/sum(v.values()) < target else (lo, m)
    z = sum(v.values()); return {s: x/z for s, x in v.items()}
np = Counter(r["rating"] for r in P)
def setw(base):
    t = tilt(base, PLAY[0])
    for r in P: r["w"] = t[r["rating"]]*len(P)/np[r["rating"]]
    return t
for r in P: r["groups"] = [g for g, p in G if re.search(p, r["text"], re.I)]
t = setw({s: 1 for s in range(1, 6)}); pAlt = share(P, settle, True)  # check: a flat star shape instead
t = setw(sh)
def bootp(reps=600):  # redraw within each star level, because the count per level was fixed by the copying
    rnd = random.Random(1); acc = defaultdict(list); by = {s: [r for r in P if r["rating"] == s] for s in np}
    for _ in range(reps):
        d = share([rnd.choice(v) for v in by.values() for _ in v], settle, True)
        for i in settle: acc[i].append(d[i])
    return {i: [round(sorted(v)[int(reps*.05)]), round(sorted(v)[int(reps*.95)])] for i, v in acc.items()}
play = {"n": len(P), "stars": {s: np[s] for s in range(1, 6)}, "mix": {s: round(100*t[s]) for s in t}, "public": PLAY, "all": share(P, barriers+["BATCH", "SMOOTH"], True), "fix": share(P, settle, True), "alt": pAlt, "range": bootp(),
  "nApp": {i: sum(r["theme"] == i for r in P) for i in names}, "wall1": sum(r["theme"] == "PAYWALL" and r["rating"] <= 2 for r in P), "low": np[1]+np[2]}
appN = len(C); C += P
raw["items"] += P
KEY = lambda r: "Splitwise, Play Store" if r["source"] == "Play Store" else "Splitwise, App Store" if r["product"] == "Splitwise" else r["product"] or r["source"]
SRC = ["Splitwise, App Store", "Splitwise, Play Store"]
out = {"play": play, "counts": {"collected": len(raw["items"]), "candidates": len(C), "labelled": sum(r["theme"] != "NONE" for r in C)},
  "log": raw["log"], "bias": bias, "themes": {i: sum(r["theme"] == i for r in C) for i in names},
  "sources": {k: {"collected": len(a), "read": sum(KEY(r) == k for r in C), "relevant": sum(KEY(r) == k and r["theme"] != "NONE" for r in C), "from": min(r["date"] for r in a), "to": max(r["date"] for r in a)} for k in SRC for a in [[r for r in raw["items"] if KEY(r) == k]]},
  "allRaw": share(app, barriers+["BATCH","SMOOTH"], False), "allFix": share(app, barriers+["BATCH","SMOOTH"], True),
  "raw": share(app, settle, False), "fix": share(app, settle, True), "range": boot(app, settle), "nApp": {i: sum(r["theme"] == i for r in app) for i in names},
  "breadth": {i: sorted({KEY(r) for r in C if r["theme"] == i}) for i in names},
  "stars": {i: Counter(r["rating"] for r in C if r["theme"] == i and r["rating"]) for i in names},
  "era": {k: {"n": len(v), **{i: sum(r["theme"] == i for r in v) for i in names}} for k, v in {"before": [r for r in app if r["date"] < EV], "after": [r for r in app if r["date"] >= EV]}.items()},
  "groups": {g: {i: sum(r["theme"] == i and g in r["groups"] for r in C) for i in settle} for g, _ in G}}
# Four items from sources that were later removed were redrawn from Play Store reviews of the same theme (seed 20).
# Hand-label set: drawn once at random within each theme (seed 20), never an item quoted on the page, then fixed
out["gold1"] = [397, 661, 176, 644, 586, 3203, 3470, 270, 255, 469, 337, 312, 525, 537, 3249, 300, 3358, 648, 414, 736]  # first check, done 25 Dec 2026
out["gold"] = json.load(open("data/round3.json"))["round3"]  # third check: 20 reviews drawn at random, seed 2026
json.dump(out, open(sys.argv[4], "w"), indent=1); json.dump([r for r in C if r["source"] != "Play Store"], open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("play","counts","bias","sources","allRaw","allFix","raw","fix","range","nApp","breadth","groups")}, indent=0))
json.dump(P, open("data/play_labelled.json", "w"), ensure_ascii=False, indent=1)
