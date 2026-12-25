"""Makes the public copy for Vercel from discovery-engine.html. Run after build.py. Needs Node with Playwright, to read the exact prompts the page builds."""
import json, subprocess, sys, zipfile, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=ROOT+"/public-version"
JS=r"""
const {chromium}=require(require('child_process').execSync('npm root -g').toString().trim()+'/playwright');
(async()=>{const b=await chromium.launch(),p=await b.newPage();
await p.addInitScript(()=>{const f=async m=>{window.chat=m;return{text:'x',truncated:false}};f.json=async t=>{window.label=t;return[]};window.claude={use:async()=>f}});
await p.goto('file://'+process.argv[1]);await p.click('#co');await p.fill('#ci','upi');await p.keyboard.press('Enter');await p.waitForFunction(()=>window.chat);await p.click('#cx');
await p.click('nav a[href="#try"]');await p.click('#run');await p.waitForFunction(()=>window.label);
const o=await p.evaluate(()=>{const D=JSON.parse(document.getElementById('d').textContent),T=Object.fromEntries(D.book.themes.map(t=>[t.id,t]));
return{system:chat[0].content,label:label.slice(0,label.indexOf('\n\nPosts:\n')),sent:chat.at(-1).content,
reviews:Object.fromEntries([...D.items,...D.rd].map(x=>[x.n,`[${x.n}] ${x.src}, ${x.t?`${x.stars||'?'} stars, `:''}${x.date}, ${x.t?`theme "${T[x.t].name}"`:'Reddit comment, '+x.group.toLowerCase()}: ${JSON.stringify(x.text)}`]))}});
await b.close();process.stdout.write(JSON.stringify(o))})()"""
d=json.loads(subprocess.run(["node","-e",JS,ROOT+"/discovery-engine.html"],capture_output=True,text=True,check=True).stdout)
lines=[l for l in d.pop("sent").split("\n\nQUESTION\n")[0].split("\n")[1:]]
for l in lines: assert l==d["reviews"][l[1:l.index("]")]],l   # server copy of each review is identical to what the page sends
json.dump(d,open(OUT+"/lib/data.json","w"),ensure_ascii=False)
s=open(ROOT+"/discovery-engine.html").read()
API="""<script>
self.engineApi=(()=>{const call=async(body,signal)=>{let r;try{r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal})}catch(e){throw{code:e.name==='AbortError'?'cancelled':'unreachable'}}
const j=await r.json().catch(()=>({}));if(!r.ok)throw{code:j.code||'unreachable'};return j};
return{chat:(b,signal)=>call(b,signal),label:async posts=>(await call({kind:'label',posts})).rows}})()
</script>
"""
for a,b in [
 ('<style>\n','<meta name="robots" content="noindex">\n<style>\n'),
 ('<script id="d" type="application/json">',API+'<script id="d" type="application/json">'),
 ("<dd>Claude, using only this page's data</dd>","<dd>OpenAI, using only this page's data</dd>"),
 ("<dd>Live chat needs a Claude sign-in. Prepared answers work without it.</dd>","<dd>Open to everyone. If live chat is busy, prepared answers are shown.</dd>"),
 ("Answers use only the data on this page.","Answers use only the data on this page. Your question is sent to OpenAI, so leave out private details."),
 ("'Claude is busy or your usage limit is reached.'","'Live chat is busy or its limit is reached.'"),
 ("'Claude could not be reached.'","'Live chat could not be reached.'"),
 ("Claude could not answer that. Try asking","The AI could not answer that. Try asking"),
 ("Claude gives each a theme using the same rules as the stored reviews","An OpenAI model gives each a theme using the same rules Claude used for the stored reviews. It is a different model, so its labels may differ"),
 ("Asking Claude…","Labelling…"),
 ("'Claude is busy. Wait a minute and try again.'","'The AI is busy. Wait a minute and try again.'"),
]:
    assert s.count(a)==1,(a,s.count(a)); s=s.replace(a,b)
open(OUT+"/index.html","w").write(s)
with zipfile.ZipFile(ROOT+"/splitwise-engine-for-vercel.zip","w",zipfile.ZIP_DEFLATED) as z:
    for f in ("index.html","api/ask.js","lib/data.json"): z.write(OUT+"/"+f,f)
print("system",len(d["system"]),"label",len(d["label"]),"reviews",len(d["reviews"]),"checked",len(lines))
