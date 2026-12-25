"""Step 5: build the page. Every quote is checked word for word against its stored post; the build fails if one differs."""
import json, sys
C=json.load(open(sys.argv[1]))+json.load(open("data/play_labelled.json"));R=json.load(open(sys.argv[2]));B=json.load(open(sys.argv[3]));tpl=open(sys.argv[4]).read()
by={r["n"]:r for r in C}
SRC=lambda r:"Splitwise, Play Store" if r["source"]=="Play Store" else "Splitwise, App Store" if r["product"]=="Splitwise" else r["product"] or r["source"]
for r in C: r["text"]=" ".join(r["text"].split())
g=R["groups"]; tot=lambda k:sum(g[k].values())
from questions import Q
from reddit import NOTE
RD=json.load(open("data/reddit.json"))
GR={k:[r for r in C if k in r["groups"] and r["theme"] not in("NONE","TRACK")] for k in g}
def gline(k,w): v=GR[k]; ok=sum(r["theme"]=="SMOOTH" for r in v); return f"{ok} of {len(v)} {w}"
wall=lambda k:sum(r["theme"]=="PAYWALL" for r in GR[k])
GT="Settling without trouble is described in "+gline("Trip","reviews that mention trips")+", "+gline("Family","for family")+", "+gline("Flatmates","for flatmates")+" and "+gline("Couple","for couples")+f". These are raw counts. Trips are hit hardest by the daily limit: {wall('Trip')} of the {len(GR['Trip'])} are paywall complaints. Only {len(GR['Colleagues'])} mentions colleagues. Problems with large groups are entry work and members who do not take part."
QS=[]
for q,a,v,u,pats,quotes in Q:
    out=[]
    for name,ids in pats:
        ns=[r["n"] for r in GR[ids[3:]]] if ids[:3]=="@G:" else [r["n"] for r in C if r["theme"]==ids[1:]] if ids[0]=="@" else [int(x) for x in ids.split()]
        assert len(set(ns))==len(ns),(name,"repeat")
        for n in ns: assert by[n]["theme"]!="NONE",(name,n)
        out.append([name,[n for n in ns if n not in R["gold"]]])
    for n,t in quotes:
        assert t in by[n]["text"],(n,t); assert n not in R["gold"],n
    al={n for _,x in out for n in x}; pl=sum(n>=3000 for n in al)
    i=len(QS)+1; note,rq=NOTE.get(i,("",[])); norm=lambda t:t.replace("'","’")
    for no,t in rq: assert norm(t) in norm(RD[no-1]["text"]),(i,no)
    rd=dict(a=note,n=[[5000+no,t] for no,t in rq],k=[r["n"] for r in RD if i in r["q"]])
    QS.append(dict(rd=rd,q=q,a=GT if a=="@GROUPS" else a,s=v,u=u,p=out,c=[len(al),len(al)-pl,pl],n=quotes))
    print(len(al),len(al)-pl,pl,q[:60],[(k,len(x)) for k,x in out])
print(GT)
sample=[by[n]["text"].replace("\n"," ") for n in (278,3246,361)]
assert not set((278,3246,361)) & set(R["gold"])
def cut(t,n=420): t=" ".join(t.split()); return t if len(t)<=n else t[:n].rsplit(" ",1)[0]+"…"
need=set(R["gold"])|set(R["gold1"])|{x["n"] for k in ("round2","round3") for x in json.load(open("data/hand_labels.json"))[k]["items"]}
items=[{"n":r["n"],"src":SRC(r),"stars":r["rating"],"date":r["date"],"url":r["url"],"text":cut(r["text"],1200 if r["n"] in need else 420),"t":r["theme"],"t2":r["second"]} for r in C if r["theme"]!="NONE" or r["n"] in need]
R2={k:R[k] for k in("play","counts","bias","themes","sources","allRaw","allFix","fix","range","era","nApp","gold","gold1")}
H=json.load(open("data/hand_labels.json"));R2["first"]=[dict(n=n,you=H["labels"][str(n)],why=H["blank_reason"].get(str(n),""),was=H["engine_at_check"][str(n)]) for n in R["gold1"]];R2["second"]=H["round2"]["items"];R2["third"]=H["round3"]["items"]
d=json.dumps({"r":R2,"book":B,"items":items,"rd":RD,"sample":sample,"nfix":len(json.load(open("pipeline/relabel.json"))["changes"]),"qs":QS},ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
open(sys.argv[5],"w").write(tpl.replace("/*DATA*/",d)); print(len(d)//1024,"KB",len(items),"items")
